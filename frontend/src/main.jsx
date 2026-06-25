import React, { useEffect, useState } from "react"
import { createRoot } from "react-dom/client"
import { FileText, LogOut, MessageSquare, UploadCloud } from "lucide-react"
import { z } from "zod"

import "./index.css"
import { askKnowledge, clearToken, getToken, listDocuments, login, setToken, signup, uploadDocument } from "./lib/api"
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
      <Card className="w-full max-w-md backdrop-blur">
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
            {error && <p className="text-sm text-destructive font-sans">{error}</p>}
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
  const [title, setTitle] = useState("")
  const [file, setFile] = useState(null)
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  async function loadDocuments() {
    const response = await listDocuments()
    setDocuments(response)
  }

  useEffect(() => {
    loadDocuments().catch((err) => setError(err.message))
  }, [])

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

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <UploadCloud className="h-5 w-5" /> Documents
        </CardTitle>
        <CardDescription>Upload PDF, DOCX, TXT, CSV, or XLSX files.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <form className="space-y-3" onSubmit={submit}>
          <Input placeholder="Optional title" value={title} onChange={(event) => setTitle(event.target.value)} />
          <Input
            type="file"
            accept=".pdf,.docx,.txt,.csv,.xlsx"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
          />
          {error && <p className="text-sm text-destructive font-sans">{error}</p>}
          <Button disabled={loading}>{loading ? "Uploading..." : "Upload document"}</Button>
        </form>
        <div className="space-y-3">
          {documents.map((document) => (
            <div key={document.id} className="rounded-md border bg-background/60 p-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <p className="font-semibold">{document.title}</p>
                  <p className="text-xs text-muted-foreground font-sans">{document.content_type || "unknown type"}</p>
                </div>
                <Badge>{document.status}</Badge>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

function ChatPanel() {
  const [question, setQuestion] = useState("")
  const [answer, setAnswer] = useState("")
  const [sources, setSources] = useState([])
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError("")
    setLoading(true)

    try {
      const response = await askKnowledge({ question, limit: 3 })
      setAnswer(response.answer)
      setSources(response.sources)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <MessageSquare className="h-5 w-5" /> Ask your documents
        </CardTitle>
        <CardDescription>Answers are generated from retrieved document chunks.</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="space-y-3" onSubmit={submit}>
          <Textarea
            placeholder="Ask a question, e.g. How many vacation days do employees receive?"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
          {error && <p className="text-sm text-destructive font-sans">{error}</p>}
          <Button disabled={loading || !question.trim()}>{loading ? "Thinking..." : "Ask question"}</Button>
        </form>

        {answer && (
          <div className="mt-6 space-y-4">
            <div className="rounded-lg border bg-background/70 p-4">
              <p className="whitespace-pre-wrap leading-7">{answer}</p>
            </div>
            <div className="space-y-3">
              <h4 className="font-sans text-sm font-bold uppercase tracking-wide text-muted-foreground">Sources</h4>
              {sources.map((source) => (
                <div key={source.chunk_id} className="rounded-md border bg-card p-3">
                  <div className="mb-2 flex items-center gap-2">
                    <FileText className="h-4 w-4" />
                    <span className="font-semibold">{source.document_title}</span>
                    <Badge>{source.citation}</Badge>
                  </div>
                  <p className="line-clamp-4 text-sm text-muted-foreground font-sans">{source.text}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

function Dashboard({ onLogout }) {
  return (
    <main className="mx-auto min-h-screen max-w-7xl px-4 py-8">
      <header className="mb-8 flex items-center justify-between gap-4">
        <div>
          <Badge>CMBrain</Badge>
          <h1 className="mt-3 text-5xl font-bold tracking-tight">Knowledge workspace</h1>
          <p className="mt-2 max-w-2xl text-muted-foreground font-sans">
            Upload internal documents, index them locally, and ask questions with citations.
          </p>
        </div>
        <Button variant="outline" onClick={onLogout}>
          <LogOut className="mr-2 h-4 w-4" /> Logout
        </Button>
      </header>
      <div className="grid gap-6 lg:grid-cols-[420px_1fr]">
        <DocumentsPanel />
        <ChatPanel />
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
