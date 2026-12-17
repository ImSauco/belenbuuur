(() => {
    const section = document.querySelector('.home-reviews');
    const groups = section.querySelectorAll('.home-reviews-grid');
    const controls = section.querySelector('.review-controls');
    const [previous, next, toggle] = controls.querySelectorAll('button');
    const counter = controls.querySelector('span');
    const motion = matchMedia('(prefers-reduced-motion: reduce)');
    let paused = motion.matches;
    let visible = false;
    let current = 0;
    let timer;

    function show(index) {
        current = (index + groups.length) % groups.length;
        groups.forEach((group, i) => group.setAttribute('aria-hidden', String(i !== current)));
        counter.textContent = `${current + 1} / ${groups.length}`;
    }

    function refresh() {
        clearInterval(timer);
        toggle.textContent = paused ? 'Reanudar' : 'Pausar';
        if (!paused && visible && !document.hidden) {
            timer = setInterval(() => show(current + 1), 18000);
        }
    }

    function browse(step) {
        paused = true;
        show(current + step);
        refresh();
    }

    previous.addEventListener('click', () => browse(-1));
    next.addEventListener('click', () => browse(1));
    toggle.addEventListener('click', () => {
        paused = !paused;
        refresh();
    });
    motion.addEventListener('change', () => {
        paused = motion.matches;
        refresh();
    });
    document.addEventListener('visibilitychange', refresh);
    show(0);
    controls.hidden = false;
    refresh();
    new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        refresh();
    }).observe(section);
})();
