(function () {
    const baseSvg = (paths, options = {}) => {
        const attrs = {
            viewBox: "0 0 256 256",
            fill: "none",
            xmlns: "http://www.w3.org/2000/svg",
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "stroke-width": options.strokeWidth || "16",
            stroke: "currentColor",
            ...options.attrs,
        };

        const attrString = Object.entries(attrs)
            .map(([key, value]) => `${key}="${value}"`)
            .join(" ");

        return `<svg ${attrString}>${paths}</svg>`;
    };

    const icons = {
        "bi-search": baseSvg('<circle cx="116" cy="116" r="68"></circle><line x1="164.08" y1="164.08" x2="216" y2="216"></line>'),
        "bi-x-lg": baseSvg('<line x1="56" y1="56" x2="200" y2="200"></line><line x1="200" y1="56" x2="56" y2="200"></line>'),
        "bi-robot": baseSvg('<rect x="52" y="72" width="152" height="120" rx="32"></rect><path d="M96 72V48h64v24"></path><circle cx="100" cy="124" r="12"></circle><circle cx="156" cy="124" r="12"></circle><path d="M92 164h72"></path><path d="M52 120H32"></path><path d="M224 120h-20"></path>'),
        "bi-card-text": baseSvg('<rect x="44" y="52" width="168" height="152" rx="20"></rect><line x1="80" y1="96" x2="176" y2="96"></line><line x1="80" y1="128" x2="176" y2="128"></line><line x1="80" y1="160" x2="144" y2="160"></line>'),
        "bi-info-circle-fill": baseSvg('<circle cx="128" cy="128" r="92"></circle><line x1="128" y1="112" x2="128" y2="168"></line><circle cx="128" cy="84" r="10" fill="currentColor" stroke="none"></circle>'),
        "bi-info-circle": baseSvg('<circle cx="128" cy="128" r="92"></circle><line x1="128" y1="116" x2="128" y2="172"></line><circle cx="128" cy="84" r="8"></circle>'),
        "bi-palette-fill": baseSvg('<path d="M128 40c-48.6 0-88 35.8-88 80 0 39.4 30.3 72 68 72h18a18 18 0 0 0 0-36h-6a14 14 0 0 1-14-14c0-7.7 6.3-14 14-14h24c39.8 0 72-32.2 72-72S175.7 40 128 40Z"></path><circle cx="84" cy="110" r="10" fill="currentColor" stroke="none"></circle><circle cx="118" cy="84" r="10" fill="currentColor" stroke="none"></circle><circle cx="160" cy="86" r="10" fill="currentColor" stroke="none"></circle><circle cx="176" cy="122" r="10" fill="currentColor" stroke="none"></circle>', { attrs: { fill: "currentColor", stroke: "none" } }),
        "bi-download": baseSvg('<path d="M128 40v112"></path><path d="M84 108l44 44 44-44"></path><path d="M48 196h160"></path>'),
        "bi-clipboard": baseSvg('<rect x="64" y="52" width="128" height="152" rx="20"></rect><path d="M96 52h64v24H96z"></path>'),
        "bi-save": baseSvg('<path d="M64 48h108l20 20v140H64z"></path><path d="M92 48v52h72V48"></path><rect x="92" y="144" width="72" height="40" rx="8"></rect>'),
        "bi-file-zip": baseSvg('<path d="M72 40h76l44 44v132H72z"></path><path d="M148 40v44h44"></path><path d="M112 80h16"></path><path d="M112 104h16"></path><path d="M112 128h16"></path><path d="M112 152h32"></path>'),
        "bi-trash": baseSvg('<path d="M56 72h144"></path><path d="M96 72V56h64v16"></path><path d="M72 72l10 128h92l10-128"></path><line x1="104" y1="104" x2="104" y2="176"></line><line x1="152" y1="104" x2="152" y2="176"></line>'),
        "bi-stars": baseSvg('<path d="M92 64l10 26 26 10-26 10-10 26-10-26-26-10 26-10z"></path><path d="M184 120l6 16 16 6-16 6-6 16-6-16-16-6 16-6z"></path>'),
        "bi-arrow-down-circle": baseSvg('<circle cx="128" cy="128" r="92"></circle><path d="M128 76v72"></path><path d="M92 132l36 36 36-36"></path>'),
        "bi-collection": baseSvg('<rect x="40" y="72" width="112" height="120" rx="16"></rect><rect x="104" y="48" width="112" height="120" rx="16"></rect>'),
        "bi-list-check": baseSvg('<path d="M44 72h28"></path><path d="M44 128h28"></path><path d="M44 184h28"></path><path d="M104 72h108"></path><path d="M104 128h108"></path><path d="M104 184h108"></path><path d="M66 70l12 12 22-24"></path><path d="M66 126l12 12 22-24"></path><path d="M66 182l12 12 22-24"></path>'),
        "bi-magic": baseSvg('<path d="M56 200 184 72"></path><path d="M150 50l10-22 10 22 22 10-22 10-10 22-10-22-22-10z"></path><path d="M198 118l6-14 6 14 14 6-14 6-6 14-6-14-14-6z"></path>'),
        "bi-lightbulb": baseSvg('<path d="M92 176h72"></path><path d="M102 204h52"></path><path d="M88 150c-18-13.2-28-33-28-54 0-37.6 30.4-68 68-68s68 30.4 68 68c0 21-10 40.8-28 54"></path>'),
        "bi-basket": baseSvg('<path d="M44 100h168l-16 92H60z"></path><path d="M84 100l44-48 44 48"></path><line x1="96" y1="132" x2="96" y2="168"></line><line x1="160" y1="132" x2="160" y2="168"></line>'),
        "bi-upload": baseSvg('<path d="M128 152V48"></path><path d="M84 92l44-44 44 44"></path><path d="M48 196h160"></path>'),
        "bi-cloud-arrow-up": baseSvg('<path d="M88 192H72a40 40 0 1 1 4-79.8A60 60 0 0 1 188 96a36 36 0 1 1-4 72h-32"></path><path d="M128 176V96"></path><path d="M96 128l32-32 32 32"></path>'),
        "bi-wrench-adjustable-circle": baseSvg('<circle cx="128" cy="128" r="92"></circle><path d="M154 82a34 34 0 0 0-42 42l-44 44a16 16 0 1 0 22 22l44-44a34 34 0 0 0 42-42l-24 24-22-6-6-22z"></path>'),
        "bi-shield-lock": baseSvg('<path d="M128 24l72 28v56c0 48-30.8 91.2-72 104-41.2-12.8-72-56-72-104V52z"></path><rect x="98" y="110" width="60" height="44" rx="10"></rect><path d="M110 110v-12a18 18 0 0 1 36 0v12"></path>'),
        "bi-house": baseSvg('<path d="M40 116 128 48l88 68"></path><path d="M72 104v96h112v-96"></path><path d="M108 200v-56h40v56"></path>'),
        "bi-key": baseSvg('<circle cx="84" cy="140" r="32"></circle><path d="M112 140h92"></path><path d="M172 140v24"></path><path d="M196 140v16"></path>'),
        "bi-box-arrow-right": baseSvg('<path d="M148 48h36a20 20 0 0 1 20 20v120a20 20 0 0 1-20 20h-36"></path><path d="M116 88l40 40-40 40"></path><path d="M156 128H52"></path>'),
        "bi-person-lock": baseSvg('<circle cx="88" cy="88" r="32"></circle><path d="M36 196a56 56 0 0 1 104 0"></path><rect x="144" y="124" width="60" height="44" rx="10"></rect><path d="M156 124v-12a18 18 0 0 1 36 0v12"></path>'),
        "bi-creative-commons": baseSvg('<circle cx="128" cy="128" r="92"></circle><circle cx="96" cy="128" r="22"></circle><path d="M110 118a18 18 0 1 0 0 20"></path><circle cx="160" cy="128" r="22"></circle><path d="M174 118a18 18 0 1 0 0 20"></path>'),
        "bi-0-circle": baseSvg('<circle cx="128" cy="128" r="92"></circle><ellipse cx="128" cy="128" rx="32" ry="48"></ellipse>'),
        "bi-check-circle-fill": baseSvg('<circle cx="128" cy="128" r="92"></circle><path d="M84 128l28 28 60-64"></path>'),
        "bi-hourglass-split": baseSvg('<path d="M72 40h112"></path><path d="M72 216h112"></path><path d="M88 40c0 40 40 48 40 88s-40 48-40 88"></path><path d="M168 40c0 40-40 48-40 88s40 48 40 88"></path>'),
        "bi-moon-fill": baseSvg('<path d="M168 32a88 88 0 1 0 56 160A96 96 0 1 1 168 32Z"></path>', { attrs: { fill: "currentColor", stroke: "none" } }),
        "bi-sun-fill": baseSvg('<circle cx="128" cy="128" r="36"></circle><path d="M128 28v28"></path><path d="M128 200v28"></path><path d="M28 128h28"></path><path d="M200 128h28"></path><path d="M57 57l20 20"></path><path d="M179 179l20 20"></path><path d="M199 57l-20 20"></path><path d="M77 179l-20 20"></path>'),
    };

    function findIconClass(el) {
        return Array.from(el.classList).find((cls) => cls.startsWith("bi-"));
    }

    function renderElement(el) {
        const iconClass = findIconClass(el);
        if (!iconClass || !icons[iconClass]) return;
        if (el.dataset.phRendered === iconClass) return;
        el.innerHTML = icons[iconClass];
        el.dataset.phRendered = iconClass;
        el.setAttribute("aria-hidden", "true");
    }

    function renderLocalIcons(root = document) {
        root.querySelectorAll(".bi").forEach(renderElement);
    }

    document.addEventListener("DOMContentLoaded", function () {
        renderLocalIcons(document);

        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.type === "attributes" && mutation.target.classList.contains("bi")) {
                    mutation.target.dataset.phRendered = "";
                    renderElement(mutation.target);
                }
                if (mutation.type === "childList") {
                    mutation.addedNodes.forEach((node) => {
                        if (node.nodeType !== 1) return;
                        if (node.classList && node.classList.contains("bi")) {
                            renderElement(node);
                        }
                        if (node.querySelectorAll) {
                            renderLocalIcons(node);
                        }
                    });
                }
            });
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: ["class"],
        });
    });

    window.renderLocalIcons = renderLocalIcons;
})();
