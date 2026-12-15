// Older File Forge servers wrote Python NaN literals for skipped metrics.
// Match quoted strings first so filenames and skip reasons are preserved.
export function parseInitialData(text) {
  return JSON.parse(text.replace(/"(?:\\.|[^"\\])*"|\bNaN\b/g, token => token === "NaN" ? "null" : token));
}
