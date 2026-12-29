import axios from "axios";
const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    (import.meta.env.DEV ? "http://127.0.0.1:8000" : location.origin),
});
export default async function request(
  url,
  method = "GET",
  data,
  responseType = "json",
) {
  const token = sessionStorage.getItem("tb");
  try {
    return (
      await api({
        url,
        method,
        data,
        responseType,
        timeout:url.startsWith("/defense/")?18000:url==="/passport/scan"?38000:url==="/agents/chat"?6000:url.startsWith("/agents/")?5000:0,
        headers: token ? { Authorization: "Bearer " + token } : {},
      })
    ).data;
  } catch (e) {
    if (
      e.response?.status === 401 &&
      (!url.startsWith("/auth/") || url === "/auth/me") &&
      token === sessionStorage.getItem("tb")
    ) {
      sessionStorage.removeItem("tb");
      location.replace("./index.html");
    }
    const d = e.response?.data?.detail;
    throw Error(
      Array.isArray(d)
        ? d.map((x) => x.loc.slice(1).join(".") + " " + x.msg).join(", ")
        : d || "Request failed. Check your connection and try again.",
    );
  }
}
