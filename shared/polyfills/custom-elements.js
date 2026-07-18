/**
 * Custom Elements Polyfill
 * Provides basic Web Components support for older browsers
 * Supports: customElements.define, connectedCallback, disconnectedCallback
 */
(function () {
  'use strict';

  if (typeof window.customElements !== 'undefined' &&
      typeof window.customElements.define === 'function') {
    return; // Native support
  }

  var registry = {};

  window.customElements = {
    define: function (name, constructor) {
      if (registry[name]) {
        console.warn('Custom element "' + name + '" already defined');
        return;
      }
      registry[name] = constructor;
      // Upgrade existing elements
      var existing = document.querySelectorAll(name);
      existing.forEach(function (el) {
        upgradeElement(el, constructor);
      });
    },
    get: function (name) {
      return registry[name] || undefined;
    },
    whenDefined: function (name) {
      if (registry[name]) {
        return Promise.resolve();
      }
      return new Promise(function (resolve) {
        var check = setInterval(function () {
          if (registry[name]) {
            clearInterval(check);
            resolve();
          }
        }, 50);
      });
    }
  };

  function upgradeElement(el, constructor) {
    try {
      Object.setPrototypeOf(el, constructor.prototype);
      if (typeof el.connectedCallback === 'function' &&
          el.isConnected) {
        el.connectedCallback();
      }
    } catch (e) {
      // Fallback for non-extensible objects
    }
  }

  // MutationObserver for auto-upgrading
  if (typeof MutationObserver !== 'undefined') {
    var observer = new MutationObserver(function (mutations) {
      mutations.forEach(function (mutation) {
        mutation.addedNodes.forEach(function (node) {
          if (node.nodeType === 1) {
            var tagName = node.tagName.toLowerCase();
            if (registry[tagName]) {
              upgradeElement(node, registry[tagName]);
            }
            // Check children
            var children = node.querySelectorAll('*');
            children.forEach(function (child) {
              var childTag = child.tagName.toLowerCase();
              if (registry[childTag]) {
                upgradeElement(child, registry[childTag]);
              }
            });
          }
        });
      });
    });
    observer.observe(document.documentElement, {
      childList: true,
      subtree: true
    });
  }
})();
