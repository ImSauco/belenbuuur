// Los enlaces siguen funcionando como anclas si se desactiva JavaScript.
(() => {
    const menu = document.querySelector('.collabs-menu');
    const links = [...menu.querySelectorAll('.collabs-menu-nav a')];
    const panels = links.map(link => document.getElementById(link.hash.slice(1)).closest('main > section'));
    const stack = menu.querySelector('.collabs-menu-media');
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
    const photos = links.map((link, index) => {
        const photo = index === 0 ? stack.querySelector('img') : new Image();
        photo.alt = link.dataset.menuAlt;
        photo.onerror = () => {
            photo.onerror = null;
            if (link.dataset.menuFallback !== link.dataset.menuImage) {
                photo.src = link.dataset.menuFallback;
            }
        };
        if (index !== 0) {
            photo.loading = 'lazy';
            photo.src = link.dataset.menuImage;
            stack.append(photo);
        }
        return photo;
    });
    let front = 0;
    let destination = 0;
    let moving = false;

    function arrange() {
        photos.forEach((photo, i) => {
            const depth = (i - front + photos.length) % photos.length;
            photo.dataset.depth = depth;
            photo.setAttribute('aria-hidden', String(depth !== 0));
        });
    }

    // Siempre avanzar en el orden del menú. Un cambio de destino no encola giros.
    async function preview(link = links[0]) {
        destination = links.indexOf(link);
        if (moving) return;
        moving = true;
        try {
            while (front !== destination) {
                if (reducedMotion.matches || !stack.getClientRects().length) {
                    front = destination;
                    arrange();
                    break;
                }
                const next = (front + 1) % photos.length;
                await photos[next].decode().catch(() => {});
                if (front === destination) break;
                const outgoing = photos[front];
                front = next;
                arrange();
                outgoing.classList.add('is-turning');
                const turn = outgoing.getAnimations().find(a => a.animationName === 'service-photo-turn');
                if (turn) await turn.finished.catch(() => {});
                outgoing.classList.remove('is-turning');
            }
        } finally {
            moving = false;
        }
    }
    arrange();

    function render() {
        const target = document.getElementById(location.hash.slice(1));
        const active = panels.find(panel => panel.contains(target));
        menu.classList.toggle('has-selection', Boolean(active));
        panels.forEach((panel, i) => {
            panel.hidden = panel !== active;
            links[i].setAttribute('aria-expanded', String(panel === active));
        });
        if (active && target !== active && !links.some(link => link.hash === location.hash)) {
            target.scrollIntoView({block: 'start'});
        } else {
            window.scrollTo({top: 0, behavior: 'instant'});
        }
    }

    links.forEach((link, i) => {
        link.setAttribute('aria-controls', panels[i].id);
        link.addEventListener('mouseenter', () => preview(link));
        link.addEventListener('focus', () => preview(link));
        link.addEventListener('click', event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
            event.preventDefault();
            const url = new URL(location.href);
            url.hash = panels[i].hidden ? link.hash : '';
            history.pushState(null, '', url);
            render();
        });
    });
    menu.addEventListener('mouseleave', () => preview());
    menu.addEventListener('focusout', event => {
        if (!menu.contains(event.relatedTarget)) preview();
    });
    window.addEventListener('hashchange', render);
    render();
})();
