(() => {
  "use strict";

  const root = document.documentElement;
  const themeMeta = document.querySelector('meta[name="theme-color"]');
  const themeToggle = document.querySelector("[data-theme-toggle]");
  const navToggle = document.querySelector("[data-nav-toggle]");
  const primaryNav = document.getElementById("site-navigation");

  const moon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.2 15.4A8.4 8.4 0 0 1 8.6 3.8 8.7 8.7 0 1 0 20.2 15.4Z"/></svg>';
  const sun = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/></svg>';
  const menuIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
  const closeIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>';

  function applyTheme(theme, persist = false) {
    const next = theme === "dark" ? "dark" : "light";
    root.dataset.theme = next;
    root.style.colorScheme = next;

    if (themeMeta) {
      themeMeta.content = next === "dark" ? "#0b1020" : "#f7f8fc";
    }

    if (themeToggle) {
      const label = next === "dark" ? "Switch to light mode" : "Switch to dark mode";
      themeToggle.setAttribute("aria-label", label);
      themeToggle.title = label;
      themeToggle.setAttribute("aria-pressed", String(next === "dark"));
      themeToggle.innerHTML = next === "dark" ? sun : moon;
    }

    if (persist) {
      try { localStorage.setItem("vtf-theme", next); } catch (_) {}
    }
  }

  let savedTheme = null;
  try { savedTheme = localStorage.getItem("vtf-theme"); } catch (_) {}
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(savedTheme === "dark" || savedTheme === "light" ? savedTheme : (prefersDark ? "dark" : "light"));

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      applyTheme(root.dataset.theme === "dark" ? "light" : "dark", true);
    });
  }

  if (navToggle && primaryNav) {
    function setNavigationOpen(open, restoreFocus = false) {
      primaryNav.classList.toggle("is-open", open);
      navToggle.setAttribute("aria-expanded", String(open));
      navToggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
      navToggle.title = open ? "Close navigation" : "Open navigation";
      navToggle.innerHTML = open ? closeIcon : menuIcon;
      if (!open && restoreFocus) navToggle.focus();
    }

    navToggle.addEventListener("click", () => {
      const isOpen = navToggle.getAttribute("aria-expanded") === "true";
      setNavigationOpen(!isOpen);
    });

    primaryNav.addEventListener("click", event => {
      if (event.target.closest("a")) setNavigationOpen(false);
    });

    document.addEventListener("click", event => {
      const isOpen = navToggle.getAttribute("aria-expanded") === "true";
      if (isOpen && !primaryNav.contains(event.target) && !navToggle.contains(event.target)) {
        setNavigationOpen(false);
      }
    });

    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && navToggle.getAttribute("aria-expanded") === "true") {
        setNavigationOpen(false, true);
      }
    });

    const desktopLayout = window.matchMedia("(min-width: 901px)");
    const closeForDesktop = event => {
      if (event.matches) setNavigationOpen(false);
    };
    if (typeof desktopLayout.addEventListener === "function") {
      desktopLayout.addEventListener("change", closeForDesktop);
    } else if (typeof desktopLayout.addListener === "function") {
      desktopLayout.addListener(closeForDesktop);
    }
  }

  const header = document.querySelector(".site-header");
  const toc = document.querySelector(".toc");
  if (!header || !toc) return;

  const links = Array.from(toc.querySelectorAll('.toc-links a[href^="#"]'));
  const sections = links.map(link => document.getElementById(link.getAttribute("href").slice(1)));
  if (!links.length || sections.some(section => !section)) return;

  const rail = toc.querySelector(".toc-links");
  const mobile = window.matchMedia("(max-width: 980px)");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let headerHeight = 78;
  let tocHeight = 0;
  let activeId = "";
  let frame = 0;

  function measure() {
    headerHeight = Math.ceil(header.getBoundingClientRect().height);
    tocHeight = mobile.matches ? Math.ceil(toc.getBoundingClientRect().height) : 0;
    root.style.setProperty("--anchor-offset", (headerHeight + tocHeight + 18) + "px");
  }

  function setActive(id, reveal = false) {
    const active = links.find(link => link.getAttribute("href").slice(1) === id);
    if (!active) return;

    const changed = activeId !== id;
    activeId = id;
    links.forEach(link => {
      if (link === active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });

    if ((changed || reveal) && mobile.matches && rail) {
      const railBounds = rail.getBoundingClientRect();
      const linkBounds = active.getBoundingClientRect();

      if (linkBounds.left < railBounds.left + 8) {
        rail.scrollBy({ left: linkBounds.left - railBounds.left - 8, behavior: reducedMotion.matches ? "auto" : "smooth" });
      } else if (linkBounds.right > railBounds.right - 8) {
        rail.scrollBy({ left: linkBounds.right - railBounds.right + 8, behavior: reducedMotion.matches ? "auto" : "smooth" });
      }
    }
  }

  function updateActive() {
    const marker = window.scrollY + headerHeight + tocHeight + 22;
    let current = sections[0];

    sections.forEach(section => {
      if (section.getBoundingClientRect().top + window.scrollY <= marker) current = section;
    });

    if (window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4) {
      current = sections[sections.length - 1];
    }

    setActive(current.id);
  }

  function schedule() {
    if (frame) return;
    frame = window.requestAnimationFrame(() => {
      frame = 0;
      updateActive();
    });
  }

  function navigateTo(id, smooth = true, pushHistory = false) {
    const target = sections.find(section => section.id === id);
    if (!target) return;

    measure();

    if (pushHistory) {
      const url = new URL(window.location.href);
      url.hash = id;
      window.history.pushState({ section: id }, "", url);
    }

    const top = target.getBoundingClientRect().top + window.scrollY - headerHeight - tocHeight - 15;
    window.scrollTo({
      top: Math.max(0, top),
      behavior: smooth && !reducedMotion.matches ? "smooth" : "auto"
    });
    setActive(id, true);

    const heading = target.querySelector("h1, h2, h3") || target;
    const hadTabindex = heading.hasAttribute("tabindex");
    if (!hadTabindex) heading.setAttribute("tabindex", "-1");
    heading.focus({ preventScroll: true });

    if (!hadTabindex) {
      heading.addEventListener("blur", () => heading.removeAttribute("tabindex"), { once: true });
    }
  }

  links.forEach(link => {
    link.addEventListener("click", event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      navigateTo(link.getAttribute("href").slice(1), true, true);
    });
  });

  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", () => {
    measure();
    schedule();
  }, { passive: true });
  window.addEventListener("popstate", () => {
    const id = window.location.hash.slice(1);
    if (sections.some(section => section.id === id)) navigateTo(id, false);
    else schedule();
  });
  window.addEventListener("pageshow", () => {
    measure();
    schedule();
  });

  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(() => {
      measure();
      schedule();
    });
    observer.observe(header);
    observer.observe(toc);
  }

  measure();
  window.requestAnimationFrame(() => {
    measure();
    const id = window.location.hash.slice(1);
    if (sections.some(section => section.id === id)) navigateTo(id, false);
    else updateActive();
  });
})();
