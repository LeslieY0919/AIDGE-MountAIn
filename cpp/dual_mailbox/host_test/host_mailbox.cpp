// Test hôte de la boîte aux lettres : deux fils d'exécution jouent le HP et le HE (cf. REQ-026).
//   host_mailbox   -> code de sortie 0 si tout passe
#define DUAL_HOST 1
#include <atomic>
#include <cstdio>
#include <cstring>
#include <thread>

#include "dual_mailbox.hpp"

using namespace dual;

static int g_fail = 0;
#define CHECK(c) do { if (!(c)) { std::printf("ÉCHEC ligne %d : %s\n", __LINE__, #c); ++g_fail; } } while (0)

static uint32_t checksum(const Request& r) {
    uint32_t s = r.frame * 2654435761u + r.n_boxes;
    for (uint32_t i = 0; i < r.n_boxes; ++i)
        s = s * 31 + static_cast<uint32_t>(r.boxes[i].x1 + r.boxes[i].y2) + static_cast<uint32_t>(r.boxes[i].score);
    return s;
}

static Request make(uint32_t frame) {
    Request r{};
    r.frame = frame;
    r.n_boxes = frame % (kMaxBoxes + 1);
    for (uint32_t i = 0; i < r.n_boxes; ++i) {
        r.boxes[i] = {static_cast<float>(frame + i), 1.0f, 2.0f, static_cast<float>(frame * 3 + i),
                      static_cast<float>((frame + i) & 255u), i};
    }
    return r;
}

static void run(uint32_t n, uint32_t depth) {
    static DualMailboxMem mem;
    std::memset(&mem, 0, sizeof mem);
    DualMailbox hp(&mem), he(&mem);
    hp.reset();
    std::atomic<uint32_t> he_ok{0};
    std::thread t_he([&] {
        for (uint32_t i = 1; i <= n; ++i) {
            Request r{};
            if (!he.take(r, 200000000u)) return;
            Response a{};
            a.frame = r.frame;
            a.n_boxes = r.n_boxes;
            a.classify_us = checksum(r);
            for (uint32_t k = 0; k < r.n_boxes; ++k) a.class_id[k] = static_cast<int32_t>(r.frame + k);
            if (!he.complete(a, 200000000u)) return;
            he_ok = i;
        }
    });
    // depth = 1 : séquentiel ; depth = 2 : le HP publie N+1 avant de lire la réponse N (pipelining)
    // (le créneau de demande se libère dès que le HE l'a copié, pas à la réponse)
    uint32_t sent = 0, got = 0;
    while (got < n) {
        while (sent < n && sent - got < depth) {
            CHECK(hp.post(make(sent + 1), 200000000u));
            ++sent;
        }
        Response a{};
        CHECK(hp.wait_response(a, 200000000u));
        ++got;
        const Request r = make(got);
        CHECK(a.frame == got);
        CHECK(a.n_boxes == r.n_boxes);
        CHECK(a.classify_us == checksum(r));
        for (uint32_t k = 0; k < r.n_boxes; ++k) CHECK(a.class_id[k] == static_cast<int32_t>(got + k));
        if (g_fail) break;
    }
    t_he.join();
    CHECK(he_ok == n);
    std::printf("n=%u depth=%u : %s\n", n, depth, g_fail ? "ÉCHEC" : "ok");
}

int main() {
    run(200000, 1);
    run(200000, 2);

    // Délais : personne ne répond
    DualMailboxMem mem;
    std::memset(&mem, 0, sizeof mem);
    DualMailbox hp(&mem), he(&mem);
    Request r{};
    Response a{};
    CHECK(!he.take(r, 1000));              // rien à prendre
    CHECK(hp.post(make(1), 1000));
    CHECK(!hp.post(make(2), 1000));        // créneau non libéré : refus borné
    CHECK(!hp.wait_response(a, 1000));     // pas de réponse
    CHECK(he.take(r, 1000) && r.frame == 1);
    CHECK(hp.post(make(2), 1000));         // libéré : la demande suivante passe avant la réponse
    CHECK(he.complete(Response{}, 1000));
    CHECK(!he.complete(Response{}, 1000)); // réponse précédente non acquittée : refus borné
    CHECK(hp.wait_response(a, 1000));
    std::printf("%s\n", g_fail ? "ÉCHEC" : "boîte aux lettres : ok");
    return g_fail ? 1 : 0;
}
