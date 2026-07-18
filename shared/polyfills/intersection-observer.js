/* SiteCreat general Polyfill: IntersectionObserver */
/* support: IE11, Safari < 12.1 */
if (!('IntersectionObserver' in window) ||
    !('IntersectionObserverEntry' in window)) {
    const registry = [];

    function IntersectionObserver(callback, options) {
        this.callback = callback;
        this.elements = [];
        this.threshold = (options && options.threshold) || 0;
        this.root = (options && options.root) || null;
        this.rootMargin = (options && options.rootMargin) || '0px';
    }

    IntersectionObserver.prototype.observe = function(element) {
        this.elements.push(element);
        registry.push({ observer: this, element: element });
    };

    IntersectionObserver.prototype.unobserve = function(element) {
        this.elements = this.elements.filter(function(el) { return el !== element; });
        const idx = registry.findIndex(function(r) { return r.element === element && r.observer === this; }.bind(this));
        if (idx >= 0) registry.splice(idx, 1);
    };

    IntersectionObserver.prototype.disconnect = function() {
        this.elements = [];
        registry = registry.filter(function(r) { return r.observer !== this; }.bind(this));
    };

    window.IntersectionObserver = IntersectionObserver;
    window.IntersectionObserverEntry = function() {};

    // Polyfill: use scroll/resize 事件simulate
    function checkIntersections() {
        registry.forEach(function(entry) {
            const rect = entry.element.getBoundingClientRect();
            const isVisible = rect.top < window.innerHeight && rect.bottom > 0 &&
                              rect.left < window.innerWidth && rect.right > 0;
            entry.observer.callback([{
                target: entry.element,
                isIntersecting: isVisible,
                intersectionRatio: isVisible ? 1 : 0,
                time: Date.now(),
            }], entry.observer);
        });
    }

    window.addEventListener('scroll', checkIntersections, { passive: true });
    window.addEventListener('resize', checkIntersections);
    window.addEventListener('load', checkIntersections);
}
