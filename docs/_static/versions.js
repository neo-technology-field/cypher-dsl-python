// Sphinx loads this in the head, so listen on the document rather than on the select.
document.addEventListener("change", (event) => {
  const select = event.target.closest?.(".version-switcher select");
  if (select) {
    window.location.assign(select.value);
  }
});
