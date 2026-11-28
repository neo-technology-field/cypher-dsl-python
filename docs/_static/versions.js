// The version chooser navigates when a version is selected. The template carries the same
// entries as links inside <noscript>, so navigation does not depend on this file.
document.querySelectorAll(".version-switcher select").forEach((select) => {
  select.addEventListener("change", () => window.location.assign(select.value));
});
