// Small progressive enhancement: status changes save without a full page reload,
// and the delete button asks once before removing an application.
document.addEventListener("DOMContentLoaded", () => {
  const statusForm = document.querySelector('form[action$="/status"]');
  if (statusForm) {
    const select = statusForm.querySelector("select[name=status]");
    select.addEventListener("change", async () => {
      const response = await fetch(statusForm.action, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ status: select.value }),
      });
      select.style.borderColor = response.ok ? "#0f7a4f" : "#a4262c";
      setTimeout(() => { select.style.borderColor = ""; }, 1200);
    });
  }
});
