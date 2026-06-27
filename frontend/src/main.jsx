import React, { useEffect, useState } from "react"
import { createRoot } from "react-dom/client"
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  FileText,
  Gauge,
  LayoutDashboard,
  Loader2,
  Lock,
  LogOut,
  MessageSquare,
  Search,
  Settings,
  Shield,
  UploadCloud,
  Users,
} from "lucide-react"
import { z } from "zod"

import "./index.css"
import {
  askKnowledge,
  clearToken,
  getDocumentStatus,
  getSystemStatus,
  getToken,
  listAuditLogs,
  listDepartments,
  listDocuments,
  listPermissions,
  listRoles,
  listUsers,
  login,
  retryDocument,
  setToken,
  signup,
  updateUserAssignment,
  uploadDocument,
} from "./lib/api"
import { Badge } from "./components/ui/badge"
import { Button } from "./components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./components/ui/card"
import { Input } from "./components/ui/input"
import { Textarea } from "./components/ui/textarea"

const loginSchema = z.object({
  email: z.string().email(),
  password: z.string().min(1),
})

const signupSchema = z.object({
  name: z.string().min(1),
  email: z.string().email(),
  password: z.string().min(6),
})

const navItems = [
  { id: "documents", label: "Documents", icon: LayoutDashboard },
  { id: "chat", label: "Chat", icon: MessageSquare },
  { id: "admin", label: "Admin", icon: Shield },
  { id: "settings", label: "Settings", icon: Settings },
]

const documentReadPermissions = new Set([
  "documents:read_own",
  "documents:read_department",
  "documents:read_all",
])

function formatDate(value) {
  if (!value) return "n/a"
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value))
}

function statusClass(status) {
  if (status === "ready" || status === "online") return "border-emerald-200 bg-emerald-50 text-emerald-700"
  if (status === "failed" || status === "offline") return "border-red-200 bg-red-50 text-red-700"
  if (status === "processing" || status === "pending") return "border-amber-200 bg-amber-50 text-amber-700"
  return ""
}

function EmptyState({ icon: Icon, title, description }) {
  return (
    <div className="rounded-xl border border-dashed bg-background/55 p-8 text-center">
      <Icon className="mx-auto h-9 w-9 text-muted-foreground" />
      <h3 className="mt-4 text-xl font-semibold">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-sm text-muted-foreground font-sans">{description}</p>
    </div>
  )
}

function ErrorMessage({ message }) {
  if (!message) return null
  return (
    <div className="flex items-start gap-2 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700 font-sans">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  )
}

function AuthScreen({ onAuthed }) {
  const [mode, setMode] = useState("login")
  const [form, setForm] = useState({ name: "", email: "", password: "" })
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError("")
    setLoading(true)

    try {
      if (mode === "signup") {
        const payload = signupSchema.parse(form)
        await signup(payload)
      }

      const credentials = loginSchema.parse({ email: form.email, password: form.password })
      const response = await login(credentials)
      setToken(response.access_token)
      onAuthed()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center px-4">
      <Card className="w-full max-w-md border-teal-900/10 bg-card/90 backdrop-blur">
        <CardHeader>
          <Badge className="w-fit">Knowledge Edition</Badge>
          <CardTitle className="text-4xl">Private document AI</CardTitle>
          <CardDescription>Sign in to upload documents and ask grounded questions.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={submit}>
            {mode === "signup" && (
              <Input
                placeholder="Name"
                value={form.name}
                onChange={(event) => setForm({ ...form, name: event.target.value })}
              />
            )}
            <Input
              placeholder="Email"
              type="email"
              value={form.email}
              onChange={(event) => setForm({ ...form, email: event.target.value })}
            />
            <Input
              placeholder="Password"
              type="password"
              value={form.password}
              onChange={(event) => setForm({ ...form, password: event.target.value })}
            />
            <ErrorMessage message={error} />
            <Button className="w-full" disabled={loading}>
              {loading ? "Please wait..." : mode === "login" ? "Login" : "Create account"}
            </Button>
          </form>
          <Button
            className="mt-3 w-full"
            variant="ghost"
            onClick={() => setMode(mode === "login" ? "signup" : "login")}
          >
            {mode === "login" ? "Need an account?" : "Already have an account?"}
          </Button>
        </CardContent>
      </Card>
    </main>
  )
}

function DocumentsPanel() {
  const [documents, setDocuments] = useState([])
  const [statuses, setStatuses] = useState({})
  const [title, setTitle] = useState("")
  const [file, setFile] = useState(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [retryingIds, setRetryingIds] = useState([])

  async function loadDocuments() {
    setRefreshing(true)
    try {
      const response = await listDocuments()
      setDocuments(response)
      await refreshStatuses(response)
    } finally {
      setRefreshing(false)
    }
  }

  async function refreshStatuses(items = documents) {
    const nextStatuses = {}
    await Promise.all(
      items.map(async (document) => {
        try {
          nextStatuses[document.id] = await getDocumentStatus(document.id)
        } catch {
          nextStatuses[document.id] = { status: document.status, chunks_count: 0 }
        }
      })
    )
    setStatuses(nextStatuses)
  }

  useEffect(() => {
    loadDocuments().catch((err) => setError(err.message))
  }, [])

  useEffect(() => {
    if (!documents.some((document) => ["pending", "processing"].includes(document.status))) return undefined
    const timer = setInterval(() => loadDocuments().catch((err) => setError(err.message)), 5000)
    return () => clearInterval(timer)
  }, [documents])

  async function submit(event) {
    event.preventDefault()
    setError("")

    if (!file) {
      setError("Choose a document first.")
      return
    }

    setLoading(true)
    try {
      await uploadDocument({ file, title })
      setTitle("")
      setFile(null)
      event.target.reset()
      await loadDocuments()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function retryFailedDocument(documentId) {
    setError("")
    setRetryingIds((current) => [...current, documentId])
    try {
      await retryDocument(documentId)
      await loadDocuments()
    } catch (err) {
      setError(err.message)
    } finally {
      setRetryingIds((current) => current.filter((id) => id !== documentId))
    }
  }

  const readyCount = documents.filter((document) => document.status === "ready").length
  const processingCount = documents.filter((document) => ["pending", "processing"].includes(document.status)).length
  const failedCount = documents.filter((document) => document.status === "failed").length

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Ready" value={readyCount} icon={CheckCircle2} tone="green" />
        <MetricCard label="Processing" value={processingCount} icon={Loader2} tone="amber" />
        <MetricCard label="Failed" value={failedCount} icon={AlertCircle} tone="red" />
      </section>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <CardTitle className="flex items-center gap-2">
                <UploadCloud className="h-5 w-5" /> Document dashboard
              </CardTitle>
              <CardDescription>Upload PDF, DOCX, TXT, MD, CSV, or XLSX files and monitor indexing.</CardDescription>
            </div>
            <Button variant="outline" onClick={() => loadDocuments().catch((err) => setError(err.message))}>
              {refreshing ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Activity className="mr-2 h-4 w-4" />}
              Refresh
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-5">
          <form className="grid gap-3 md:grid-cols-[1fr_1fr_auto]" onSubmit={submit}>
            <Input placeholder="Optional title" value={title} onChange={(event) => setTitle(event.target.value)} />
            <Input
              type="file"
              accept=".pdf,.docx,.txt,.md,.csv,.xlsx"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
            />
            <Button disabled={loading}>{loading ? "Uploading..." : "Upload"}</Button>
          </form>
          <ErrorMessage message={error} />
          {documents.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No documents yet"
              description="Upload one internal document to start building your searchable company knowledge base."
            />
          ) : (
            <div className="grid gap-3">
              {documents.map((document) => {
                const status = statuses[document.id]
                const chunks = status?.chunks_count ?? 0
                const isRetrying = retryingIds.includes(document.id)
                return (
                  <div key={document.id} className="rounded-xl border bg-background/70 p-4">
                    <div className="flex flex-wrap items-start justify-between gap-4">
                      <div className="min-w-0">
                        <p className="truncate text-lg font-semibold">{document.title}</p>
                        <p className="mt-1 text-xs text-muted-foreground font-sans">
                          {document.content_type || "unknown type"} · Uploaded {formatDate(document.created_at)}
                        </p>
                      </div>
                      <Badge className={statusClass(document.status)}>{document.status}</Badge>
                    </div>
                    <div className="mt-4 grid gap-3 md:grid-cols-3">
                      <DocumentStat label="Chunks" value={chunks} />
                      <DocumentStat label="Owner" value={document.owner_id ? `User #${document.owner_id}` : "n/a"} />
                      <DocumentStat label="Updated" value={formatDate(document.updated_at)} />
                    </div>
                    {document.status === "failed" && (
                      <div className="mt-4 flex justify-end">
                        <Button
                          variant="outline"
                          onClick={() => retryFailedDocument(document.id)}
                          disabled={isRetrying}
                        >
                          {isRetrying ? "Retrying..." : "Retry processing"}
                        </Button>
                      </div>
                    )}
                    {["pending", "processing"].includes(document.status) && (
                      <div className="mt-4 h-2 overflow-hidden rounded-full bg-muted">
                        <div className="h-full w-2/3 animate-pulse rounded-full bg-primary" />
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function DocumentStat({ label, value }) {
  return (
    <div className="rounded-lg bg-muted/55 p-3">
      <p className="text-xs uppercase tracking-wide text-muted-foreground font-sans">{label}</p>
      <p className="mt-1 truncate text-sm font-semibold font-sans">{value}</p>
    </div>
  )
}

function MetricCard({ label, value, icon: Icon, tone }) {
  const colors = {
    green: "text-emerald-700",
    amber: "text-amber-700",
    red: "text-red-700",
  }

  return (
    <Card className="bg-card/80">
      <CardContent className="flex items-center justify-between p-5">
        <div>
          <p className="text-sm text-muted-foreground font-sans">{label}</p>
          <p className="mt-1 text-3xl font-bold">{value}</p>
        </div>
        <Icon className={`h-8 w-8 ${colors[tone]}`} />
      </CardContent>
    </Card>
  )
}

function ChatPanel() {
  const [question, setQuestion] = useState("")
  const [answer, setAnswer] = useState("")
  const [sources, setSources] = useState([])
  const [activeSource, setActiveSource] = useState(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError("")
    setLoading(true)
    setAnswer("")
    setSources([])
    setActiveSource(null)

    try {
      const response = await askKnowledge({ question, limit: 3 })
      setAnswer(response.answer)
      setSources(response.sources)
      setActiveSource(response.sources[0] || null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_420px]">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5" /> Ask your documents
          </CardTitle>
          <CardDescription>Answers are generated from retrieved document chunks with citations.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={submit}>
            <Textarea
              className="min-h-36"
              placeholder="Ask a question, e.g. How many vacation days do employees receive?"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
            />
            <ErrorMessage message={error} />
            <div className="flex flex-wrap items-center gap-3">
              <Button disabled={loading || !question.trim()}>
                {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Search className="mr-2 h-4 w-4" />}
                {loading ? "Searching and answering..." : "Ask question"}
              </Button>
              <p className="text-sm text-muted-foreground font-sans">Uses top 3 matching chunks.</p>
            </div>
          </form>

          {loading && (
            <div className="mt-6 rounded-xl border bg-background/70 p-5">
              <div className="flex items-center gap-3 text-muted-foreground font-sans">
                <Loader2 className="h-5 w-5 animate-spin" />
                Retrieving document context and generating a concise answer...
              </div>
            </div>
          )}

          {!loading && !answer && (
            <div className="mt-6">
              <EmptyState
                icon={MessageSquare}
                title="Ask a grounded question"
                description="The answer will cite the document chunks used, so you can inspect where the response came from."
              />
            </div>
          )}

          {answer && (
            <div className="mt-6 space-y-4">
              <div className="rounded-xl border bg-background/80 p-5">
                <p className="whitespace-pre-wrap leading-7">{answer}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {sources.map((source, index) => (
                  <button
                    key={source.chunk_id}
                    className="rounded-full border bg-muted px-3 py-1 text-xs font-semibold text-muted-foreground transition hover:bg-background font-sans"
                    onClick={() => setActiveSource(source)}
                  >
                    Source {index + 1}: {source.citation}
                  </button>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="xl:sticky xl:top-6 xl:self-start">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" /> Source preview
          </CardTitle>
          <CardDescription>Inspect the retrieved text behind the answer.</CardDescription>
        </CardHeader>
        <CardContent>
          {!activeSource ? (
            <EmptyState
              icon={FileText}
              title="No source selected"
              description="Ask a question and select a citation to preview source text."
            />
          ) : (
            <div className="space-y-4">
              <div>
                <p className="font-semibold">{activeSource.document_title}</p>
                <p className="mt-1 text-xs text-muted-foreground font-sans">
                  {activeSource.citation} · Chunk {activeSource.chunk_index} · Score {activeSource.score.toFixed(3)}
                </p>
              </div>
              <p className="max-h-[520px] overflow-auto rounded-lg border bg-background/70 p-4 text-sm leading-6 text-muted-foreground font-sans">
                {activeSource.text}
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function AdminPanel() {
  const [data, setData] = useState({ users: [], roles: [], departments: [], permissions: [], auditLogs: [] })
  const [assignments, setAssignments] = useState({})
  const [savingUserIds, setSavingUserIds] = useState([])
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(true)

  async function loadAdmin() {
    setError("")
    setLoading(true)
    try {
      const [users, roles, departments, permissions, auditLogs] = await Promise.all([
        listUsers(),
        listRoles(),
        listDepartments(),
        listPermissions(),
        listAuditLogs(),
      ])
      setData({ users, roles, departments, permissions, auditLogs: auditLogs.slice().reverse().slice(0, 25) })
      setAssignments(
        Object.fromEntries(
          users.map((user) => [
            user.id,
            {
              role_id: user.role_id === null ? "" : String(user.role_id),
              department_id: user.department_id === null ? "" : String(user.department_id),
            },
          ])
        )
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function saveAssignment(userId) {
    const assignment = assignments[userId]
    if (!assignment) return

    setError("")
    setSavingUserIds((current) => [...current, userId])
    try {
      await updateUserAssignment(userId, {
        role_id: assignment.role_id === "" ? null : Number(assignment.role_id),
        department_id: assignment.department_id === "" ? null : Number(assignment.department_id),
      })
      await loadAdmin()
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingUserIds((current) => current.filter((id) => id !== userId))
    }
  }

  useEffect(() => {
    loadAdmin()
  }, [])

  if (loading) {
    return <LoadingCard title="Loading admin data" />
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Lock className="h-5 w-5" /> Admin access
          </CardTitle>
          <CardDescription>Admin pages require admin permissions.</CardDescription>
        </CardHeader>
        <CardContent>
          <ErrorMessage message={error} />
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Users" value={data.users.length} icon={Users} tone="green" />
        <MetricCard label="Roles" value={data.roles.length} icon={Shield} tone="amber" />
        <MetricCard label="Permissions" value={data.permissions.length} icon={Lock} tone="red" />
      </section>
      <Card>
        <CardHeader>
          <CardTitle>User assignments</CardTitle>
          <CardDescription>Assign roles and departments to signed-up users.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <ErrorMessage message={error} />
          {data.users.length === 0 ? (
            <EmptyState
              icon={Users}
              title="No users yet"
              description="Signed-up users will appear here for role and department assignment."
            />
          ) : (
            <div className="grid gap-3">
              {data.users.map((user) => {
                const assignment = assignments[user.id] || { role_id: "", department_id: "" }
                const isSaving = savingUserIds.includes(user.id)
                return (
                  <div key={user.id} className="rounded-xl border bg-background/70 p-4">
                    <div className="grid gap-3 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_auto] lg:items-end">
                      <div>
                        <p className="font-semibold">{user.name}</p>
                        <p className="mt-1 text-sm text-muted-foreground font-sans">{user.email}</p>
                      </div>
                      <label className="grid gap-2 text-sm font-sans">
                        <span className="text-muted-foreground">Role</span>
                        <select
                          className="h-10 rounded-md border bg-card px-3 py-2 text-sm outline-none transition focus:ring-2 focus:ring-primary font-sans"
                          value={assignment.role_id}
                          onChange={(event) =>
                            setAssignments((current) => ({
                              ...current,
                              [user.id]: { ...assignment, role_id: event.target.value },
                            }))
                          }
                        >
                          <option value="">No role</option>
                          {data.roles.map((role) => (
                            <option key={role.id} value={role.id}>
                              {role.name}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label className="grid gap-2 text-sm font-sans">
                        <span className="text-muted-foreground">Department</span>
                        <select
                          className="h-10 rounded-md border bg-card px-3 py-2 text-sm outline-none transition focus:ring-2 focus:ring-primary font-sans"
                          value={assignment.department_id}
                          onChange={(event) =>
                            setAssignments((current) => ({
                              ...current,
                              [user.id]: { ...assignment, department_id: event.target.value },
                            }))
                          }
                        >
                          <option value="">No department</option>
                          {data.departments.map((department) => (
                            <option key={department.id} value={department.id}>
                              {department.name}
                            </option>
                          ))}
                        </select>
                      </label>
                      <Button onClick={() => saveAssignment(user.id)} disabled={isSaving}>
                        {isSaving ? "Saving..." : "Apply"}
                      </Button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>
      <div className="grid gap-6 xl:grid-cols-2">
        <TableCard
          title="Users"
          description="Registered users with current role and department assignments."
          columns={["Name", "Email", "Role", "Department"]}
          rows={data.users.map((user) => [
            user.name,
            user.email,
            data.roles.find((role) => role.id === user.role_id)?.name || "none",
            data.departments.find((department) => department.id === user.department_id)?.name || "none",
          ])}
        />
        <TableCard
          title="Roles"
          description="System roles available for access control."
          columns={["ID", "Name", "Created"]}
          rows={data.roles.map((role) => [role.id, role.name, formatDate(role.created_at)])}
        />
      </div>
      <TableCard
        title="Permissions"
        description="Atomic permissions currently seeded in the platform."
        columns={["ID", "Name", "Created"]}
        rows={data.permissions.map((permission) => [permission.id, permission.name, formatDate(permission.created_at)])}
      />
      <TableCard
        title="Audit logs"
        description="Latest security and knowledge actions."
        columns={["Action", "Resource", "User", "Time"]}
        rows={data.auditLogs.map((log) => [
          log.action,
          log.resource_type || "n/a",
          log.user_id ? `#${log.user_id}` : "system",
          formatDate(log.created_at),
        ])}
      />
    </div>
  )
}

function SettingsPanel() {
  const [status, setStatus] = useState(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(true)

  async function loadStatus() {
    setError("")
    setLoading(true)
    try {
      setStatus(await getSystemStatus())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadStatus()
  }, [])

  if (loading) return <LoadingCard title="Checking system status" />

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Settings className="h-5 w-5" /> Settings
              </CardTitle>
              <CardDescription>Current local AI and service configuration.</CardDescription>
            </div>
            <Button variant="outline" onClick={loadStatus}>
              <Activity className="mr-2 h-4 w-4" /> Refresh
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <ErrorMessage message={error} />
          {status && (
            <div className="grid gap-4 md:grid-cols-2">
              <SettingBlock label="Chat model" value={status.models.chat} />
              <SettingBlock label="Embedding model" value={status.models.embedding} />
            </div>
          )}
        </CardContent>
      </Card>

      {status && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Gauge className="h-5 w-5" /> Service health
            </CardTitle>
            <CardDescription>Basic runtime checks from the API container.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 md:grid-cols-3">
            {Object.entries(status.services).map(([name, serviceStatus]) => (
              <div key={name} className="rounded-xl border bg-background/70 p-4">
                <p className="capitalize font-semibold">{name}</p>
                <Badge className={`mt-3 ${statusClass(serviceStatus)}`}>{serviceStatus}</Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  )
}

function SettingBlock({ label, value }) {
  return (
    <div className="rounded-xl border bg-background/70 p-4">
      <p className="text-sm text-muted-foreground font-sans">{label}</p>
      <p className="mt-2 break-all text-lg font-semibold">{value}</p>
    </div>
  )
}

function TableCard({ title, description, columns, rows }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="overflow-auto rounded-xl border">
          <table className="w-full min-w-[520px] border-collapse text-sm font-sans">
            <thead className="bg-muted/70 text-left text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                {columns.map((column) => (
                  <th key={column} className="px-4 py-3 font-bold">
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td className="px-4 py-6 text-center text-muted-foreground" colSpan={columns.length}>
                    No records found.
                  </td>
                </tr>
              ) : (
                rows.map((row, rowIndex) => (
                  <tr key={rowIndex} className="border-t bg-background/55">
                    {row.map((cell, cellIndex) => (
                      <td key={cellIndex} className="px-4 py-3">
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  )
}

function LoadingCard({ title }) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-6 text-muted-foreground font-sans">
        <Loader2 className="h-5 w-5 animate-spin" />
        {title}
      </CardContent>
    </Card>
  )
}

function Dashboard({ onLogout }) {
  const [workspaceStatus, setWorkspaceStatus] = useState(null)
  const [workspaceError, setWorkspaceError] = useState("")
  const [workspaceLoading, setWorkspaceLoading] = useState(true)
  const [activeView, setActiveView] = useState("chat")

  const titles = {
    documents: ["Document dashboard", "Upload, monitor, and verify document processing."],
    chat: ["Knowledge chat", "Ask grounded questions and inspect citations."],
    admin: ["Admin console", "Review users, roles, permissions, and audit activity."],
    settings: ["System settings", "Check local model configuration and service health."],
  }

  useEffect(() => {
    async function loadWorkspaceStatus() {
      setWorkspaceError("")
      setWorkspaceLoading(true)
      try {
        setWorkspaceStatus(await getSystemStatus())
      } catch (err) {
        setWorkspaceError(err.message)
      } finally {
        setWorkspaceLoading(false)
      }
    }

    loadWorkspaceStatus()
  }, [])

  const permissions = new Set(workspaceStatus?.permissions || [])
  const visibleNavItems = navItems.filter((item) => {
    if (item.id === "documents") return permissions.has("documents:upload")
    if (item.id === "chat") {
      return permissions.has("documents:upload") || Array.from(documentReadPermissions).some((permission) => permissions.has(permission))
    }
    if (item.id === "admin") {
      return (
        permissions.has("users:read") ||
        permissions.has("users:manage") ||
        permissions.has("roles:read") ||
        permissions.has("roles:manage") ||
        permissions.has("permissions:manage") ||
        permissions.has("audit_logs:read")
      )
    }
    return true
  })

  useEffect(() => {
    if (workspaceLoading || visibleNavItems.length === 0) return
    if (!visibleNavItems.some((item) => item.id === activeView)) {
      setActiveView(visibleNavItems[0].id)
    }
  }, [activeView, visibleNavItems, workspaceLoading])

  if (workspaceLoading) {
    return <LoadingCard title="Loading workspace" />
  }

  if (workspaceError) {
    return (
      <main className="min-h-screen px-4 py-6 lg:px-8">
        <div className="mx-auto max-w-3xl">
          <ErrorMessage message={workspaceError} />
        </div>
      </main>
    )
  }

  return (
    <main className="min-h-screen px-4 py-6 lg:px-8">
      <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[1fr_260px]">
        <section className="min-w-0">
          <header className="mb-6 rounded-2xl border bg-card/80 p-6 shadow-sm backdrop-blur">
            <Badge>CMBrain</Badge>
            <h1 className="mt-3 text-4xl font-bold tracking-tight md:text-5xl">{titles[activeView][0]}</h1>
            <p className="mt-2 max-w-2xl text-muted-foreground font-sans">{titles[activeView][1]}</p>
          </header>
          {activeView === "documents" && <DocumentsPanel />}
          {activeView === "chat" && <ChatPanel />}
          {activeView === "admin" && <AdminPanel />}
          {activeView === "settings" && <SettingsPanel />}
        </section>

        <aside className="order-first lg:order-last">
          <div className="sticky top-6 rounded-2xl border bg-card/90 p-3 shadow-sm backdrop-blur">
            <div className="mb-3 rounded-xl bg-primary p-4 text-primary-foreground">
              <p className="text-lg font-bold">Knowledge</p>
              <p className="mt-1 text-xs opacity-85 font-sans">Private AI workspace</p>
            </div>
            <nav className="grid gap-2">
              {visibleNavItems.map((item) => {
                const Icon = item.icon
                const active = activeView === item.id
                return (
                  <button
                    key={item.id}
                    className={`flex items-center justify-between rounded-xl px-4 py-3 text-left text-sm font-semibold transition font-sans ${
                      active ? "bg-muted text-foreground" : "text-muted-foreground hover:bg-muted/70 hover:text-foreground"
                    }`}
                    onClick={() => setActiveView(item.id)}
                  >
                    <span className="flex items-center gap-3">
                      <Icon className="h-4 w-4" />
                      {item.label}
                    </span>
                  </button>
                )
              })}
            </nav>
            <Button className="mt-4 w-full" variant="outline" onClick={onLogout}>
              <LogOut className="mr-2 h-4 w-4" /> Logout
            </Button>
          </div>
        </aside>
      </div>
    </main>
  )
}

function App() {
  const [authed, setAuthed] = useState(Boolean(getToken()))

  function logout() {
    clearToken()
    setAuthed(false)
  }

  if (!authed) {
    return <AuthScreen onAuthed={() => setAuthed(true)} />
  }

  return <Dashboard onLogout={logout} />
}

createRoot(document.getElementById("root")).render(<App />)
