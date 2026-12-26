(function () {
  const sidebarEl = document.getElementById("app-sidebar");
  const backdropEl = document.getElementById("sidebar-backdrop");
  const mobileOpenBtn = document.getElementById("mobile-sidebar-open");
  const mobileCloseBtn = document.getElementById("mobile-sidebar-close");

  function openMobileSidebar() {
    if (!sidebarEl || !backdropEl) return;
    sidebarEl.classList.remove("-translate-x-full");
    sidebarEl.classList.add("translate-x-0");
    backdropEl.classList.remove("hidden");
    if (mobileOpenBtn) mobileOpenBtn.setAttribute("aria-expanded", "true");
    document.body.classList.add("overflow-hidden");
  }

  function closeMobileSidebar() {
    if (!sidebarEl || !backdropEl) return;
    const wasOpen = !backdropEl.classList.contains("hidden");
    sidebarEl.classList.add("-translate-x-full");
    sidebarEl.classList.remove("translate-x-0");
    backdropEl.classList.add("hidden");
    if (mobileOpenBtn) mobileOpenBtn.setAttribute("aria-expanded", "false");
    if (wasOpen) document.body.classList.remove("overflow-hidden");
  }

  if (mobileOpenBtn) mobileOpenBtn.addEventListener("click", openMobileSidebar);
  if (mobileCloseBtn) mobileCloseBtn.addEventListener("click", closeMobileSidebar);
  if (backdropEl) backdropEl.addEventListener("click", closeMobileSidebar);

  const commodityToggle = document.getElementById("nav-commodity-toggle");
  const commoditySubmenu = document.getElementById("nav-commodity-submenu");
  const commodityChevron = document.getElementById("nav-commodity-chevron");

  if (commodityToggle && commoditySubmenu) {
    commodityToggle.addEventListener("click", function () {
      const isHidden = commoditySubmenu.classList.toggle("hidden");
      commodityToggle.setAttribute("aria-expanded", isHidden ? "false" : "true");
      if (commodityChevron) {
        commodityChevron.classList.toggle("rotate-180", !isHidden);
      }
    });
  }

  const userWrapper = document.getElementById("user-menu-wrapper");
  const userToggle = document.getElementById("user-menu-toggle");
  const userPanel = document.getElementById("user-menu-panel");
  const userChevron = document.getElementById("user-menu-chevron");

  function closeUserMenu() {
    if (!userPanel) return;
    userPanel.classList.add("hidden");
    if (userToggle) userToggle.setAttribute("aria-expanded", "false");
    if (userChevron) userChevron.classList.remove("rotate-180");
  }

  if (userToggle && userPanel) {
    userToggle.addEventListener("click", function (event) {
      event.stopPropagation();
      const isHidden = userPanel.classList.toggle("hidden");
      userToggle.setAttribute("aria-expanded", isHidden ? "false" : "true");
      if (userChevron) userChevron.classList.toggle("rotate-180", !isHidden);
    });
  }

  const searchWrapper = document.getElementById("shell-search-wrapper");
  const searchInput = document.getElementById("shell-search-input");
  const searchResults = document.getElementById("shell-search-results");
  const searchEmpty = document.getElementById("shell-search-empty");
  const searchItems = searchResults
    ? Array.from(searchResults.querySelectorAll("[data-search-item]"))
    : [];
  let activeSearchIndex = -1;

  function getVisibleSearchItems() {
    return searchItems.filter(function (item) {
      return !item.classList.contains("hidden");
    });
  }

  function clearSearchHighlight() {
    searchItems.forEach(function (item) {
      item.classList.remove("bg-[#F3F4F6]", "text-[#111827]");
    });
    activeSearchIndex = -1;
  }

  function highlightSearchItem(index) {
    const visible = getVisibleSearchItems();
    clearSearchHighlight();
    if (visible.length === 0) return;
    const bounded = (index + visible.length) % visible.length;
    activeSearchIndex = bounded;
    const target = visible[bounded];
    target.classList.add("bg-[#F3F4F6]", "text-[#111827]");
    target.scrollIntoView({ block: "nearest" });
  }

  function filterSearchItems() {
    if (!searchInput || !searchResults) return;
    const query = searchInput.value.trim().toLowerCase();
    let visibleCount = 0;
    searchItems.forEach(function (item) {
      const haystack = (
        (item.getAttribute("data-search-keywords") || "") +
        " " +
        (item.textContent || "")
      ).toLowerCase();
      const matched = !query || haystack.includes(query);
      item.classList.toggle("hidden", !matched);
      if (matched) visibleCount += 1;
    });
    if (searchEmpty) {
      searchEmpty.classList.toggle("hidden", visibleCount > 0);
    }
    clearSearchHighlight();
  }

  function openSearchResults() {
    if (!searchResults || !searchInput) return;
    filterSearchItems();
    searchResults.classList.remove("hidden");
    searchInput.setAttribute("aria-expanded", "true");
  }

  function closeSearchResults() {
    if (!searchResults || !searchInput) return;
    searchResults.classList.add("hidden");
    searchInput.setAttribute("aria-expanded", "false");
    clearSearchHighlight();
  }

  if (searchInput && searchResults) {
    searchInput.addEventListener("focus", openSearchResults);
    searchInput.addEventListener("input", openSearchResults);
    searchInput.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        if (searchResults.classList.contains("hidden")) openSearchResults();
        highlightSearchItem(activeSearchIndex + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        if (searchResults.classList.contains("hidden")) openSearchResults();
        highlightSearchItem(activeSearchIndex - 1);
      } else if (event.key === "Enter") {
        const visible = getVisibleSearchItems();
        if (!searchResults.classList.contains("hidden") && visible.length > 0) {
          event.preventDefault();
          const chosen = activeSearchIndex >= 0 ? visible[activeSearchIndex] : visible[0];
          if (chosen && chosen.href) window.location.href = chosen.href;
        }
      } else if (event.key === "Escape") {
        closeSearchResults();
        searchInput.blur();
      }
    });
  }

  document.addEventListener("click", function (event) {
    if (userWrapper && !userWrapper.contains(event.target)) {
      closeUserMenu();
    }
    if (searchWrapper && !searchWrapper.contains(event.target)) {
      closeSearchResults();
    }
  });

  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      if (searchInput) {
        event.preventDefault();
        searchInput.focus();
        openSearchResults();
      }
    } else if (event.key === "Escape") {
      closeUserMenu();
      closeSearchResults();
      closeMobileSidebar();
    }
  });

  window.addEventListener("resize", function () {
    if (window.innerWidth >= 1024) {
      closeMobileSidebar();
    }
  });

  const themeBtn = document.getElementById("theme-toggle");
  const themeIconSun = document.getElementById("theme-icon-sun");
  const themeIconMoon = document.getElementById("theme-icon-moon");

  function applyTheme(dark) {
    if (dark) {
      document.documentElement.classList.add("dark");
      if (themeIconSun) themeIconSun.style.opacity = "0";
      if (themeIconMoon) themeIconMoon.style.opacity = "1";
    } else {
      document.documentElement.classList.remove("dark");
      if (themeIconSun) themeIconSun.style.opacity = "1";
      if (themeIconMoon) themeIconMoon.style.opacity = "0";
    }
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      const isDark = document.documentElement.classList.toggle("dark");
      applyTheme(isDark);
      try { localStorage.setItem("macrokurs_theme", isDark ? "dark" : "light"); } catch (e) {}
    });
  }

  const saved = localStorage.getItem("macrokurs_theme");
  if (saved === "dark" || (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches)) {
    applyTheme(true);
  }

})();