export function isSafeName(name) {
  return (
    typeof name === "string" &&
    name.length > 0 &&
    name.length <= 120 &&
    !name.startsWith(".") &&
    !/[\/\\\0]/.test(name) &&
    !name.includes("..")
  );
}
