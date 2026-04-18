export function formatMoney(n) {
  return new Intl.NumberFormat("es-MX", {
    style: "currency",
    currency: "MXN",
    maximumFractionDigits: 2,
  }).format(n ?? 0);
}

// "DD.MM.YYYY" -> "DD MMM" (en español) para ejes compactos.
export function shortDate(ddmmyyyy) {
  const [dd, mm] = ddmmyyyy.split(".");
  const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  return `${parseInt(dd, 10)} ${meses[parseInt(mm, 10) - 1] ?? mm}`;
}
