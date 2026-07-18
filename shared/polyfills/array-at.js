/**
 * Array.prototype.at() Polyfill
 * Supports negative indexing for arrays and strings
 * TC39 Proposal: https://github.com/tc39/proposal-relative-indexing-method
 */
(function () {
  'use strict';

  // Array.prototype.at
  if (!Array.prototype.at) {
    Object.defineProperty(Array.prototype, 'at', {
      value: function at(index) {
        var len = this.length;
        var relativeIndex = Number(index);
        var k = relativeIndex >= 0 ? relativeIndex : len + relativeIndex;
        if (k < 0 || k >= len) {
          return undefined;
        }
        return this[k];
      },
      writable: true,
      configurable: true,
      enumerable: false
    });
  }

  // String.prototype.at
  if (!String.prototype.at) {
    Object.defineProperty(String.prototype, 'at', {
      value: function at(index) {
        var str = String(this);
        var len = str.length;
        var relativeIndex = Number(index);
        var k = relativeIndex >= 0 ? relativeIndex : len + relativeIndex;
        if (k < 0 || k >= len) {
          return undefined;
        }
        return str.charAt(k);
      },
      writable: true,
      configurable: true,
      enumerable: false
    });
  }

  // TypedArray.prototype.at (if TypedArrays exist)
  if (typeof Int8Array !== 'undefined' && !Int8Array.prototype.at) {
    var typedArrays = [
      Int8Array, Uint8Array, Uint8ClampedArray,
      Int16Array, Uint16Array,
      Int32Array, Uint32Array,
      Float32Array, Float64Array,
      BigInt64Array, BigUint64Array
    ];
    typedArrays.forEach(function (TypedArray) {
      if (TypedArray && TypedArray.prototype) {
        Object.defineProperty(TypedArray.prototype, 'at', {
          value: Array.prototype.at,
          writable: true,
          configurable: true,
          enumerable: false
        });
      }
    });
  }
})();
