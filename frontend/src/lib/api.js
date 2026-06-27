const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ""
const TOKEN_KEY = "cmbrain_token"

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers)
  const token = getToken()

  if (token) {
    headers.set("Authorization", `Bearer ${token}`)
  }

  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json")
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }))
    throw new Error(error.detail || "Request failed")
  }

  return response.json()
}

export function login(payload) {
  return request("/users/login", {
    method: "POST",
    body: JSON.stringify(payload),
  })
}

export function signup(payload) {
  return request("/users/", {
    method: "POST",
    body: JSON.stringify(payload),
  })
}

export function listDocuments() {
  return request("/documents/")
}

export function getDocumentStatus(documentId) {
  return request(`/documents/${documentId}/status`)
}

export function uploadDocument({ file, title }) {
  const formData = new FormData()
  formData.append("file", file)
  if (title) formData.append("title", title)

  return request("/documents/", {
    method: "POST",
    body: formData,
  })
}

export function retryDocument(documentId) {
  return request(`/documents/${documentId}/retry`, {
    method: "POST",
  })
}

export function askKnowledge(payload) {
  return request("/knowledge/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  })
}

export function listUsers() {
  return request("/users/")
}

export function updateUserAssignment(userId, payload) {
  return request(`/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  })
}

export function listDepartments() {
  return request("/departments/")
}

export function listRoles() {
  return request("/roles/")
}

export function listPermissions() {
  return request("/permissions/")
}

export function listAuditLogs() {
  return request("/audit-logs/")
}

export function getSystemStatus() {
  return request("/system/status")
}
