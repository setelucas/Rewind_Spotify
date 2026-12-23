(() => {
    "use strict";
    const panel = document.querySelector("#listening-panel");
    const form = document.querySelector("#review-panel");
    if (!panel || !form) return;
    let loaded = false, prompted = false, controllerReady = false;
    const showReview = () => {
        form.hidden = false;
        document.querySelector("#review-heading").focus();
    };
    document.querySelector("#already-listened").addEventListener("click", showReview);
    document.querySelector("#finish-listening").addEventListener("click", showReview);

    function fallback() {
        if (controllerReady) return;
        const frame = document.createElement("iframe");
        frame.src = "https://open.spotify.com/embed/" + panel.dataset.kind + "/" + panel.dataset.id;
        frame.title = "Player do Spotify";
        frame.width = "100%";
        frame.height = "352";
        frame.allow = "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
        frame.loading = "lazy";
        document.querySelector("#player-wrapper").replaceChildren(frame);
    }

    document.querySelector("#listen-now").addEventListener("click", () => {
        panel.hidden = false;
        panel.scrollIntoView({behavior: "smooth"});
        if (loaded) return;
        loaded = true;
        const target = document.querySelector("#spotify-player");
        const expected = Number(panel.dataset.endDuration || "0");
        const expectedUri = panel.dataset.endUri;
        window.onSpotifyIframeApiReady = (api) => {
            try {
                api.createController(target, {uri: panel.dataset.uri, width: "100%", height: 352}, controller => {
                    controller.addListener("ready", () => { controllerReady = true; });
                    // Only prompt when the official player reports the expected full-length
                    // track near its end. A preview, skipped item or unknown album/artist end
                    // is not treated as complete; the manual button remains available.
                    controller.addListener("playback_update", ({data}) => {
                        if (prompted || !expectedUri || expected <= 0 || data.playingURI !== expectedUri) return;
                        if (!data.isPaused && !data.isBuffering &&
                            Math.abs(data.duration - expected) < 3000 &&
                            data.position >= expected - 1200) {
                            prompted = true;
                            showReview();
                        }
                    });
                });
            } catch (_) { fallback(); }
        };
        const script = document.createElement("script");
        script.src = "https://open.spotify.com/embed/iframe-api/v1";
        script.async = true;
        script.onerror = fallback;
        document.head.append(script);
        setTimeout(fallback, 8000);
    });
    const stars = [...document.querySelectorAll(".star-option input")];
    const paint = () => {
        const value = Number(stars.find(star => star.checked)?.value || 0);
        stars.forEach(star => star.closest(".star-option").classList.toggle("filled", Number(star.value) <= value));
    };
    stars.forEach(star => star.addEventListener("change", paint));
    paint();
})();
