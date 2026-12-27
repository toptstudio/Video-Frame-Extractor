(() => {
  "use strict";

  const root = document.documentElement;
  const header = document.querySelector(".site-header");
  const toc = document.querySelector(".toc");
  if (!header || !toc) return;

  const links = Array.from(toc.querySelectorAll('.toc-links a[href^="#"]'));
  const sections = links.map(link => {
    const id = link.getAttribute("href").slice(1);
    return document.getElementById(id);
  });
  if (!links.length || sections.some(section => !section)) return;

  const track = toc.querySelector(".toc-links");
  const stickyMobile = window.matchMedia("(max-width: 900px) and (min-height: 521px)");
  const shortViewport = window.matchMedia("(max-width: 900px) and (max-height: 520px)");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  let headerHeight = 76;
  let tocHeight = 0;
  let activeId = "";
  let scheduledFrame = 0;

  const topOffset = () => (shortViewport.matches ? 0 : headerHeight) + tocHeight + 14;

  function measureLayout() {
    headerHeight = Math.ceil(header.getBoundingClientRect().height);
    tocHeight = stickyMobile.matches ? Math.ceil(toc.getBoundingClientRect().height) : 0;
    root.style.setProperty("--site-header-height", (shortViewport.matches ? 0 : headerHeight) + "px");
    root.style.setProperty("--anchor-offset", topOffset() + "px");
  }

  function revealActiveLink(link) {
    if (!stickyMobile.matches || !track || !link) return;

    const rail = track.getBoundingClientRect();
    const item = link.getBoundingClientRect();
    const inset = 8;
    let delta = 0;

    if (item.left < rail.left + inset) {
      delta = item.left - rail.left - inset;
    } else if (item.right > rail.right - inset) {
      delta = item.right - rail.right + inset;
    }

    if (delta) {
      track.scrollBy({
        left: delta,
        behavior: reducedMotion.matches ? "auto" : "smooth"
      });
    }
  }

  function setCurrentSection(id, reveal = false) {
    const active = links.find(link => link.getAttribute("href").slice(1) === id);
    if (!active) return;

    const changed = id !== activeId;
    activeId = id;

    links.forEach(link => {
      if (link === active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });

    if (changed || reveal) revealActiveLink(active);
  }

  function updateCurrentSection() {
    const marker = window.scrollY + topOffset() + 14;
    let current = sections[0];

    for (const section of sections) {
      const sectionTop = section.getBoundingClientRect().top + window.scrollY;
      if (sectionTop <= marker) current = section;
      else break;
    }

    const atPageEnd =
      window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4;
    if (atPageEnd) current = sections[sections.length - 1];

    setCurrentSection(current.id);
  }

  function scheduleCurrentSectionUpdate() {
    if (scheduledFrame) return;

    scheduledFrame = window.requestAnimationFrame(() => {
      scheduledFrame = 0;
      updateCurrentSection();
    });
  }

  function navigateToSection(id, smooth = true, updateHistory = false) {
    const target = sections.find(section => section.id === id);
    if (!target) return;

    measureLayout();

    if (updateHistory) {
      const nextUrl = new URL(window.location.href);
      nextUrl.hash = id;
      window.history.pushState({ section: id }, "", nextUrl);
    }

    const top = target.getBoundingClientRect().top + window.scrollY - topOffset();
    window.scrollTo({
      top: Math.max(0, top),
      behavior: smooth && !reducedMotion.matches ? "smooth" : "auto"
    });

    setCurrentSection(id, true);

    const heading = target.querySelector("h1, h2, h3") || target;
    const alreadyFocusable = heading.hasAttribute("tabindex");
    if (!alreadyFocusable) heading.setAttribute("tabindex", "-1");
    heading.focus({ preventScroll: true });
    if (!alreadyFocusable) {
      heading.addEventListener("blur", () => heading.removeAttribute("tabindex"), { once: true });
    }
  }

  links.forEach(link => {
    link.addEventListener("click", event => {
      if (
        event.button !== 0 ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      ) return;

      event.preventDefault();
      navigateToSection(link.getAttribute("href").slice(1), true, true);
    });
  });

  window.addEventListener("scroll", scheduleCurrentSectionUpdate, { passive: true });
  window.addEventListener("resize", () => {
    measureLayout();
    scheduleCurrentSectionUpdate();
  }, { passive: true });

  window.addEventListener("popstate", () => {
    const id = window.location.hash.slice(1);
    if (sections.some(section => section.id === id)) navigateToSection(id, false);
    else scheduleCurrentSectionUpdate();
  });

  window.addEventListener("hashchange", scheduleCurrentSectionUpdate);
  window.addEventListener("pageshow", () => {
    measureLayout();
    scheduleCurrentSectionUpdate();
  });

  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(() => {
      measureLayout();
      scheduleCurrentSectionUpdate();
    });
    observer.observe(header);
    observer.observe(toc);
  }

  measureLayout();
  window.requestAnimationFrame(() => {
    measureLayout();
    const initialId = window.location.hash.slice(1);
    if (sections.some(section => section.id === initialId)) navigateToSection(initialId, false);
    else updateCurrentSection();
  });
})();
