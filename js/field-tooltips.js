(function() {
  "use strict";

  function toArray(list) {
    return Array.prototype.slice.call(list || []);
  }

  function closeFieldTooltips(except) {
    toArray(document.querySelectorAll(".field-tip-label.is-field-tip-open")).forEach(function(trigger) {
      if (trigger !== except) {
        trigger.classList.remove("is-field-tip-open");
      }
    });
  }

  function fitFieldTooltip(trigger) {
    if (!trigger) {
      return;
    }
    var tip = trigger.querySelector(".field-tooltip");
    if (!tip) {
      return;
    }

    trigger.classList.remove("field-tip-above");
    tip.style.left = "0px";
    var viewportWidth = document.documentElement.clientWidth || window.innerWidth;
    var margin = viewportWidth <= 520 ? 12 : 16;
    tip.style.maxWidth = Math.max(240, viewportWidth - margin * 2) + "px";
    var triggerRect = trigger.getBoundingClientRect();
    var tipRect = tip.getBoundingClientRect();
    var tipWidth = tipRect.width;
    var offset = 0;

    if (triggerRect.left + tipWidth > viewportWidth - margin) {
      offset = viewportWidth - margin - tipWidth - triggerRect.left;
    }
    if (triggerRect.left + offset < margin) {
      offset = margin - triggerRect.left;
    }
    tip.style.left = Math.round(offset) + "px";

    var arrowLeft = triggerRect.width / 2 - offset - 5;
    arrowLeft = Math.max(8, Math.min(tipWidth - 20, arrowLeft));
    tip.style.setProperty("--tip-arrow-left", Math.round(arrowLeft) + "px");

    var spaceBelow = window.innerHeight - triggerRect.bottom - margin;
    var spaceAbove = triggerRect.top - margin;
    if (tipRect.height > spaceBelow && spaceAbove > spaceBelow) {
      trigger.classList.add("field-tip-above");
    }
  }

  function bindFieldTooltip(trigger) {
    if (!trigger || trigger.getAttribute("data-field-tooltip-bound") === "1") {
      return;
    }
    trigger.setAttribute("data-field-tooltip-bound", "1");
    trigger.addEventListener("mouseenter", function() {
      fitFieldTooltip(trigger);
    });
    trigger.addEventListener("focus", function() {
      fitFieldTooltip(trigger);
    });
    trigger.addEventListener("click", function(event) {
      event.stopPropagation();
      closeFieldTooltips(trigger);
      trigger.classList.add("is-field-tip-open");
      if (document.activeElement !== trigger) {
        try {
          trigger.focus({ preventScroll: true });
        } catch (ignore) {
          trigger.focus();
        }
      }
      fitFieldTooltip(trigger);
    });
  }

  function repositionOpenTooltips() {
    toArray(document.querySelectorAll(".field-tip-label.is-field-tip-open, .field-tip-label:focus")).forEach(fitFieldTooltip);
  }

  function initFieldTooltips(root) {
    var scope = root && root.querySelectorAll ? root : document;
    toArray(scope.querySelectorAll(".field-tip-label")).forEach(bindFieldTooltip);
  }

  document.addEventListener("click", function(event) {
    var node = event.target;
    while (node && node !== document) {
      if (node.classList && node.classList.contains("field-tip-label")) {
        return;
      }
      node = node.parentNode;
    }
    closeFieldTooltips(null);
  });

  document.addEventListener("keydown", function(event) {
    if (event.key === "Escape" || event.keyCode === 27) {
      closeFieldTooltips(null);
      if (document.activeElement && document.activeElement.classList && document.activeElement.classList.contains("field-tip-label")) {
        document.activeElement.blur();
      }
    }
  });

  window.addEventListener("resize", repositionOpenTooltips);
  window.addEventListener("scroll", repositionOpenTooltips, true);
  window.initFieldTooltips = initFieldTooltips;
  window.fitFieldTooltip = fitFieldTooltip;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function() {
      initFieldTooltips(document);
    });
  } else {
    initFieldTooltips(document);
  }
})();
