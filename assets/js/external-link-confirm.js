(() => {
  "use strict";

  function getExternalDestination(anchor) {
    if (!anchor || anchor.hasAttribute("download") || anchor.hasAttribute("data-skip-link-confirm")) return null;

    let destination;
    try {
      destination = new URL(anchor.href, document.baseURI);
    } catch (_) {
      return null;
    }

    if (destination.protocol === "mailto:") {
      return { destination, type: "email" };
    }

    if ((destination.protocol === "http:" || destination.protocol === "https:") &&
        destination.origin !== window.location.origin) {
      return { destination, type: "external" };
    }

    return null;
  }

  function getConfirmationMessage(destination, type) {
    if (type === "email") {
      const recipient = decodeURIComponent(destination.pathname || "").trim();
      return recipient
        ? `Open your email app to contact ${recipient}?`
        : "Open your email app to continue?";
    }

    const host = destination.hostname.replace(/^www\\./i, "");
    return `You're leaving Video Frame Extractor to visit ${host}. Continue?`;
  }

  function handleLinkActivation(event) {
    if (event.defaultPrevented) return;

    const isAuxiliaryClick = event.type === "auxclick";
    if (isAuxiliaryClick ? event.button !== 1 : event.button !== 0) return;

    const anchor = event.target instanceof Element ? event.target.closest("a[href]") : null;
    if (!anchor) return;

    const match = getExternalDestination(anchor);
    if (!match) return;

    event.preventDefault();

    const { destination, type } = match;
    if (!window.confirm(getConfirmationMessage(destination, type))) return;

    const opensNewContext =
      anchor.target.toLowerCase() === "_blank" ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      isAuxiliaryClick;

    if (opensNewContext) {
      window.open(destination.href, "_blank", "noopener,noreferrer");
      return;
    }

    if (anchor.target && anchor.target.toLowerCase() !== "_self") {
      window.open(destination.href, anchor.target, "noopener,noreferrer");
      return;
    }

    window.location.assign(destination.href);
  }

  document.addEventListener("click", handleLinkActivation, true);
  document.addEventListener("auxclick", handleLinkActivation, true);
})();
