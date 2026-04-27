// 统一配置 — 自动检测访问来源
// 本地访问用 127.0.0.1，局域网/手机访问用当前hostname
const API = location.hostname === 'localhost' || location.hostname === '127.0.0.1'
  ? 'http://127.0.0.1:8000'
  : `http://${location.hostname}:8000`;
