document.querySelector("form .notice.error")?.focus();

const reportDates = document.querySelector("[data-report-dates]");
if (reportDates) {
  const start = reportDates.elements.start;
  const end = reportDates.elements.end;

  function checkDateOrder() {
    const reversed = start.value && end.value && start.value > end.value;
    end.setCustomValidity(reversed ? "The end date must be on or after the start date." : "");
  }

  start.addEventListener("input", checkDateOrder);
  end.addEventListener("input", checkDateOrder);
  window.addEventListener("pageshow", checkDateOrder);
}
