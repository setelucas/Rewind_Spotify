/**
 * Interface de escuta e avaliação.
 *
 * O HTML de reviews/detail.html fornece os data-* do item e a duração/URI
 * esperada. O áudio fica no Spotify e esta página não registra histórico
 * de reprodução nem concede uma nota automaticamente.
 */
(() => {
    "use strict";

    const EMBED_READY_TIMEOUT_MS = 8000;
    const DURATION_TOLERANCE_MS = 3000;
    const END_PROMPT_WINDOW_MS = 1200;

    const listeningPanel = document.querySelector("#listening-panel");
    const reviewPanel = document.querySelector("#review-panel");
    if (!listeningPanel || !reviewPanel) return;
    let loaded = false, prompted = false, controllerReady = false;

    /** Abra o formulário e mova o foco para o título, sem gravar dados. */
    const showReview = () => {
        reviewPanel.hidden = false;
        document.querySelector("#review-heading").focus();
    };
    document.querySelector("#already-listened").addEventListener("click", showReview);
    document.querySelector("#finish-listening").addEventListener("click", showReview);

    /**
     * Mostre o iframe padrão quando o controller não estiver disponível.
     * Não substitui um controller que já se declarou pronto.
     */
    function showFallbackEmbed() {
        if (controllerReady) return;
        const frame = document.createElement("iframe");
        frame.src = "https://open.spotify.com/embed/" + listeningPanel.dataset.kind + "/" + listeningPanel.dataset.id;
        frame.title = "Player do Spotify";
        frame.width = "100%";
        frame.height = "352";
        frame.allow = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
        frame.loading = "lazy";
        document.querySelector("#player-wrapper").replaceChildren(frame);
    }

    document.querySelector("#listen-now").addEventListener("click", () => {
        listeningPanel.hidden = false;
        listeningPanel.scrollIntoView({behavior: "smooth"});
        if (loaded) return;
        loaded = true;
        const playerTarget = document.querySelector("#spotify-player");
        const expectedDurationMs = Number(listeningPanel.dataset.endDuration || "0");
        const expectedEndUri = listeningPanel.dataset.endUri;
        window.onSpotifyIframeApiReady = (api) => {
            try {
                api.createController(playerTarget, {uri: listeningPanel.dataset.uri, width: "100%", height: 352}, controller => {
                    controller.addListener("ready", () => { controllerReady = true; });
                    // Prévia, buffering ou outra gravação não são sinal suficiente
                    // do fim da faixa esperada. Esta heurística só convida a avaliar;
                    // a avaliação manual continua disponível, inclusive para artistas.
                    controller.addListener("playback_update", ({data}) => {
                        if (prompted || !expectedEndUri || expectedDurationMs <= 0 ||
                            data.playingURI !== expectedEndUri) return;
                        if (!data.isPaused && !data.isBuffering &&
                            Math.abs(data.duration - expectedDurationMs) < DURATION_TOLERANCE_MS &&
                            data.position >= expectedDurationMs - END_PROMPT_WINDOW_MS) {
                            prompted = true;
                            showReview();
                        }
                    });
                });
            } catch (_) { showFallbackEmbed(); }
        };
        const script = document.createElement("script");
        script.src = "https://open.spotify.com/embed/iframe-api/v1";
        script.async = true;
        script.onerror = showFallbackEmbed;
        document.head.append(script);
        // A disponibilidade da rede e do controller não pode impedir uma nota.
        setTimeout(showFallbackEmbed, EMBED_READY_TIMEOUT_MS);
    });

    const stars = [...document.querySelectorAll(".star-option input")];

    /** Sincronize apenas o estado visual com o radio selecionado. */
    const updateSelectedStars = () => {
        const selectedRating = Number(stars.find(star => star.checked)?.value || 0);
        stars.forEach(star => star.closest(".star-option").classList.toggle("filled", Number(star.value) <= selectedRating));
    };
    stars.forEach(star => star.addEventListener("change", updateSelectedStars));
    updateSelectedStars();
})();
