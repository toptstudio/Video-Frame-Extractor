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
      if (!isOpen) return;

      // Use the original event path because the button icon is replaced during its click.
      const path = typeof event.composedPath === "function" ? event.composedPath() : [];
      const insideNavigation = path.includes(primaryNav) || primaryNav.contains(event.target);
      const insideToggle = path.includes(navToggle) || navToggle.contains(event.target);
      if (!insideNavigation && !insideToggle) setNavigationOpen(false);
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

  const sectionMenu = document.querySelector("[data-section-menu]");
  const sectionMenuToggle = sectionMenu?.querySelector("[data-section-menu-toggle]");
  const sectionMenuPanel = sectionMenu?.querySelector("[data-section-menu-panel]");

  function setSectionMenuOpen(open, restoreFocus = false) {
    if (!sectionMenu || !sectionMenuToggle || !sectionMenuPanel) return;
    sectionMenuPanel.hidden = !open;
    sectionMenuToggle.setAttribute("aria-expanded", String(open));
    sectionMenuToggle.setAttribute("aria-label", open ? "Close section navigation" : "Open section navigation");
    sectionMenuToggle.title = open ? "Close section navigation" : "Open section navigation";
    if (!open && restoreFocus) sectionMenuToggle.focus();
  }

  if (sectionMenu && sectionMenuToggle && sectionMenuPanel) {
    sectionMenuToggle.addEventListener("click", () => {
      setSectionMenuOpen(sectionMenuToggle.getAttribute("aria-expanded") !== "true");
    });

    sectionMenuPanel.addEventListener("click", event => {
      if (event.target.closest(".section-menu-links a")) setSectionMenuOpen(false);
    });

    document.addEventListener("click", event => {
      if (sectionMenuToggle.getAttribute("aria-expanded") !== "true") return;
      const path = typeof event.composedPath === "function" ? event.composedPath() : [];
      const insideMenu = path.includes(sectionMenu) || sectionMenu.contains(event.target);
      if (!insideMenu) setSectionMenuOpen(false);
    });

    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && sectionMenuToggle.getAttribute("aria-expanded") === "true") {
        setSectionMenuOpen(false, true);
      }
    });
  }

  const header = document.querySelector(".site-header");
  if (!header || !sectionMenu || !sectionMenuPanel) return;

  const links = Array.from(sectionMenuPanel.querySelectorAll('.section-menu-links a[href^="#"]'));
  const sections = links.map(link => document.getElementById(link.getAttribute("href").slice(1)));
  if (!links.length || sections.some(section => !section)) return;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let headerHeight = 78;
  let activeId = "";
  let frame = 0;

  function measure() {
    headerHeight = Math.ceil(header.getBoundingClientRect().height);
    root.style.setProperty("--anchor-offset", (headerHeight + 18) + "px");
  }

  function setActive(id) {
    const active = links.find(link => link.getAttribute("href").slice(1) === id) || null;
    activeId = active ? id : "";

    links.forEach(link => {
      if (link === active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
  }

  function updateActive() {
    const marker = window.scrollY + headerHeight + 20;
    let current = null;

    sections.forEach(section => {
      if (section.getBoundingClientRect().top + window.scrollY <= marker) {
        current = section;
      }
    });

    if (window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4) {
      current = sections[sections.length - 1];
    }

    setActive(current ? current.id : "");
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

    if (pushHistory) {
      const url = new URL(window.location.href);
      const nextHash = "#" + id;
      if (url.hash !== nextHash) {
        url.hash = id;
        window.history.pushState({ section: id }, "", url);
      }
    }

    target.scrollIntoView({
      block: "start",
      inline: "nearest",
      behavior: smooth && !reducedMotion.matches ? "smooth" : "auto"
    });
    setActive(id);

    const heading = target.querySelector("h1, h2, h3") || target;
    const hadTabindex = heading.hasAttribute("tabindex");
    if (!hadTabindex) heading.setAttribute("tabindex", "-1");
    heading.focus({ preventScroll: true });

    if (!hadTabindex) {
      heading.addEventListener("blur", () => heading.removeAttribute("tabindex"), { once: true });
    }
  }

  function syncLocation() {
    const id = window.location.hash.slice(1);
    if (sections.some(section => section.id === id) && id !== activeId) {
      navigateTo(id, false);
    } else {
      schedule();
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
  window.addEventListener("popstate", syncLocation);
  window.addEventListener("hashchange", syncLocation);
  window.addEventListener("pageshow", () => {
    measure();
    syncLocation();
  });

  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(() => {
      measure();
      schedule();
    });
    observer.observe(header);
  }

  measure();
  window.requestAnimationFrame(() => {
    measure();
    const id = window.location.hash.slice(1);
    if (sections.some(section => section.id === id)) navigateTo(id, false);
    else updateActive();
  });
})();
