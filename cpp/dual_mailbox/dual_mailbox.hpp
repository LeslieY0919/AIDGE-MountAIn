// Boîte aux lettres HP -> HE -> HP en mémoire partagée (REQ-026), sans verrou ni atomique matériel.
//
// Un créneau de demande (écrit par le HP : n° d'image, boîtes) et un créneau de réponse (écrit par le HE : espèces).
// Quatre compteurs, chacun écrit par UN SEUL cœur, chacun sur sa ligne de cache de 32 octets :
//   req_seq      (HP)  numéro de la dernière demande publiée
//   released_seq (HE)  dernière demande dont le HE a fini de copier le créneau : le HP peut le réécrire
//   done_seq     (HE)  dernière réponse publiée
//   ack_seq      (HP)  dernière réponse lue : le HE peut réécrire le créneau de réponse
// Un numéro n'est jamais 0 après le premier envoi ; les compteurs ne font que croître (modulo 2^32, comparés par ==).
//
// Règle d'ordre : l'écrivain écrit les données, barrière (+ nettoyage du cache), puis le compteur ; le lecteur lit le
// compteur, invalide le cache du créneau, puis lit les données. Sur le M55 les SRAM sont en write-through, read-allocate :
// l'invalidation avant lecture est indispensable (cf. notes/2026-12-16-plan-bi-coeur.md §3).
// Attentes bornées : `spins` itérations au plus (0 = sans limite) ; faux rendu en cas de dépassement.
// Les cœurs ne partagent que la structure DualMailboxMem : le même code tourne des deux côtés.
#pragma once

#include <cstdint>
#include <initializer_list>

#include "dual_port.hpp"

namespace dual {

constexpr uint32_t kMaxBoxes = 5;   // REQ-012

struct Box {                        // 24 octets, champs de 4 octets (lisibles par la J-Link)
    float x1, y1, x2, y2;           // pixels de l'image du détecteur
    float score;
    uint32_t det_index;             // rang de la détection côté HP (pour replacer la réponse)
};

struct Request {
    uint32_t frame;                 // numéro d'image
    uint32_t n_boxes;               // <= kMaxBoxes
    uint32_t image_addr;            // adresse de l'image RGB888 source dans la SRAM (vue par les deux cœurs)
    uint32_t image_side;            // côté de l'image carrée, en pixels
    uint32_t reserved[6];
    Box boxes[kMaxBoxes];
};

constexpr uint32_t kLogits = 16;    // codes int8 gardés par imagette (comme ChainResult::logits)

struct Response {                   // une entrée par boîte de la demande, dans le même ordre
    uint32_t frame;                 // recopie de Request::frame
    uint32_t n_boxes;
    uint32_t status;                // 0 = ok, 1 = classifieur absent ou en échec, 2 = adresse d'image refusée
    uint32_t crop_us;               // somme sur les boîtes
    uint32_t classify_us;
    uint32_t classified;            // boîtes réellement classées
    int32_t class_id[kMaxBoxes];    // -1 : non classée
    float score[kMaxBoxes];
    int32_t rect[kMaxBoxes][4];     // carré recadré : left, top, right, bottom
    uint32_t patch_hash[kMaxBoxes]; // FNV-1a des octets de l'imagette
    int8_t logits[kMaxBoxes][kLogits];
    uint8_t pad[12];
};

static_assert(sizeof(Request) % 32 == 0 && sizeof(Response) % 32 == 0, "créneaux alignés sur les lignes de cache");

struct alignas(32) Counter {
    uint32_t value;
    uint32_t pad[7];
};

struct alignas(32) DualMailboxMem {
    Counter req_seq, released_seq, done_seq, ack_seq;
    Request request;
    Response response;
};

class DualMailbox {
public:
    explicit DualMailbox(DualMailboxMem* mem) : m_(mem) {}

    // À appeler par le HP avant de laisser démarrer le HE (le HE ne l'appelle pas).
    void reset() {
        for (Counter* c : {&m_->req_seq, &m_->released_seq, &m_->done_seq, &m_->ack_seq}) store(*c, 0);
        port::barrier();
    }

    // ---- HP ----
    // Publie une demande. Attend que le HE ait libéré le créneau précédent.
    bool post(const Request& r, uint32_t spins = 0) {
        const uint32_t seq = m_->req_seq.value;   // écrit par nous seuls
        if (!wait_eq(m_->released_seq, seq, spins)) return false;
        m_->request = r;
        port::clean(&m_->request, sizeof m_->request);
        port::barrier();
        store(m_->req_seq, seq + 1);
        return true;
    }
    // Attend la réponse à la plus ancienne demande non lue, la lit, l'acquitte (ordre conservé si plusieurs en vol).
    bool wait_response(Response& out, uint32_t spins = 0) {
        const uint32_t seq = m_->ack_seq.value + 1;   // écrit par nous seuls
        if (!wait_eq(m_->done_seq, seq, spins)) return false;
        port::invalidate(&m_->response, sizeof m_->response);
        out = m_->response;
        port::barrier();
        store(m_->ack_seq, seq);
        return true;
    }

    // ---- HE ----
    // Attend une demande nouvelle, la copie dans `out`, libère le créneau.
    bool take(Request& out, uint32_t spins = 0) {
        const uint32_t last = m_->released_seq.value;   // écrit par nous seuls
        uint32_t n = 0;
        while (load(m_->req_seq) == last) {
            if (spins && ++n >= spins) return false;
        }
        port::invalidate(&m_->request, sizeof m_->request);
        out = m_->request;
        port::barrier();
        store(m_->released_seq, last + 1);
        return true;
    }
    // Publie la réponse à la demande prise. Attend que le HP ait lu la réponse précédente.
    bool complete(const Response& r, uint32_t spins = 0) {
        const uint32_t seq = m_->done_seq.value;        // écrit par nous seuls
        if (!wait_eq(m_->ack_seq, seq, spins)) return false;
        m_->response = r;
        port::clean(&m_->response, sizeof m_->response);
        port::barrier();
        store(m_->done_seq, seq + 1);
        return true;
    }

private:
    static uint32_t load(const Counter& c) {
        port::invalidate(&c, sizeof c);
        return __atomic_load_n(&c.value, __ATOMIC_ACQUIRE);
    }
    static void store(Counter& c, uint32_t v) {
        __atomic_store_n(&c.value, v, __ATOMIC_RELEASE);
        port::clean(&c, sizeof c);
        port::barrier();
    }
    static bool wait_eq(const Counter& c, uint32_t v, uint32_t spins) {
        uint32_t n = 0;
        while (load(c) != v) {
            if (spins && ++n >= spins) return false;
        }
        return true;
    }
    DualMailboxMem* m_;
};

}  // namespace dual
