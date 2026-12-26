import { useEffect, useRef, useState } from "react";

import {
  jsonPost,
  publicRequest,
  createApiClient,
  streamChat
} from "./api.js";

function AuthPage({ onLogin, notice }) {
  const [register, setRegister] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      if (register) {
        await publicRequest(
          "/api/auth/register",
          jsonPost({ name, email, password })
        );

        setRegister(false);
      }

      const tokens = await publicRequest(
        "/api/auth/login",
        jsonPost({ email, password })
      );

      await onLogin(tokens);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <h1>KnowSphere</h1>

        <p className="muted">
          Intelligent Enterprise Knowledge Assistant
        </p>

        <h2>{register ? "Create account" : "Login"}</h2>

        <form onSubmit={submit}>
          {register && (
            <label>
              Name
              <input
                value={name}
                onChange={e => setName(e.target.value)}
                minLength={2}
                maxLength={100}
                required
              />
            </label>
          )}

          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              autoComplete="email"
              required
            />
          </label>

          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              minLength={register ? 15 : 1}
              maxLength={128}
              autoComplete={
                register ? "new-password" : "current-password"
              }
              required
            />
          </label>

          {notice && <p className="notice">{notice}</p>}
          {error && <p className="error">{error}</p>}

          <button type="submit" disabled={loading}>
            {loading
              ? "Please wait..."
              : register ? "Register" : "Login"}
          </button>
        </form>

        <button
          className="text-button"
          disabled={loading}
          onClick={() => {
            setRegister(!register);
            setPassword("");
            setError("");
          }}
        >
          {register
            ? "Already registered? Login"
            : "Create account"}
        </button>
      </section>
    </main>
  );
}

function normalizeSessions(data) {
  const items = Array.isArray(data)
    ? data
    : data?.sessions ?? data?.session_ids;

  if (!Array.isArray(items)) {
    throw new Error("Unexpected chat sessions response");
  }

  return items.map(item => {
    const session = typeof item === "string"
      ? { session_id: item }
      : {
          ...item,
          session_id: item.session_id ?? item.id
        };

    if (!session.session_id) {
      throw new Error("Invalid chat session");
    }

    return session;
  });
}

function Sources({ sources }) {
  if (!sources?.length) return null;

  return (
    <details className="sources">
      <summary>Sources ({sources.length})</summary>

      {sources.map((source, index) => (
        <article
          className="source"
          key={`${source.reference}-${index}`}
        >
          <strong>
            [{source.reference}] {source.file_name}
          </strong>

          <p>{source.content}</p>
        </article>
      ))}
    </details>
  );
}

function Workspace({ session, onLogout }) {
  const { client, user } = session;

  const [documents, setDocuments] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [turns, setTurns] = useState([]);
  const [question, setQuestion] = useState("");
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState("Loading...");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const fileInput = useRef(null);
  const chatEnd = useRef(null);

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const [docs, chats] = await Promise.all([
          client.json("/api/documents"),
          client.json("/api/sessions")
        ]);

        if (active) {
          setDocuments(docs);
          setSessions(normalizeSessions(chats));
        }
      } catch (error) {
        if (active) setError(error.message);
      } finally {
        if (active) setBusy("");
      }
    }

    load();

    return () => {
      active = false;
    };
  }, [client]);

  useEffect(() => {
    chatEnd.current?.scrollIntoView({
      block: "end"
    });
  }, [turns]);

  async function run(label, action) {
    setBusy(label);
    setError("");
    setNotice("");

    try {
      await action();
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy("");
    }
  }

  function newChat() {
    setActiveId(null);
    setTurns([]);
    setQuestion("");
    setError("");
  }

  function openChat(id) {
    return run("Loading conversation...", async () => {
      const data = await client.json(
        `/api/sessions/${encodeURIComponent(id)}/history`
      );

      setActiveId(id);

      setTurns(
        data.history.map(item => ({
          question: item.question,
          answer: item.answer,
          sources: []
        }))
      );

      setQuestion("");
    });
  }

  function deleteChat(id) {
    if (!window.confirm("Delete this conversation?")) {
      return;
    }

    return run("Deleting conversation...", async () => {
      await client.json(
        `/api/sessions/${encodeURIComponent(id)}`,
        { method: "DELETE" }
      );

      setSessions(previous =>
        previous.filter(item => item.session_id !== id)
      );

      if (activeId === id) {
        newChat();
      }
    });
  }

  function uploadDocument() {
    if (!file) return;

    return run("Indexing document...", async () => {
      const allowedExtensions = [
        "pdf",
        "txt",
        "csv",
        "docx"
      ];

      const extension = file.name
        .split(".")
        .pop()
        .toLowerCase();

      if (!allowedExtensions.includes(extension)) {
        throw new Error(
          "Only PDF, TXT, CSV and DOCX files are supported."
        );
      }

      if (file.size > 10 * 1024 * 1024) {
        throw new Error("Maximum file size is 10 MB.");
      }

      if (file.size === 0) {
        throw new Error("File cannot be empty.");
      }

      const formData = new FormData();

      formData.append("file", file);

      const doc = await client.json(
        "/api/documents/upload",
        {
          method: "POST",
          body: formData
        }
      );

      setDocuments(previous => [
        doc,
        ...previous.filter(
          item => item.document_id !== doc.document_id
        )
      ]);

      setFile(null);

      if (fileInput.current) {
        fileInput.current.value = "";
      }

      setNotice(`${doc.file_name}: ${doc.status}`);
    });
  }

  function deleteDocument(id) {
    if (!window.confirm("Delete this document?")) {
      return;
    }

    return run("Deleting document...", async () => {
      await client.json(
        `/api/documents/${encodeURIComponent(id)}`,
        { method: "DELETE" }
      );

      setDocuments(previous =>
        previous.filter(item => item.document_id !== id)
      );
    });
  }

  function refreshDocuments() {
    return run("Refreshing documents...", async () => {
      setDocuments(
        await client.json("/api/documents")
      );
    });
  }

  function updateLastTurn(update) {
    setTurns(previous =>
      previous.map((item, index) =>
        index === previous.length - 1
          ? update(item)
          : item
      )
    );
  }

  async function sendQuestion(event) {
    event.preventDefault();

    const text = question.trim();

    if (!text || busy) return;

    await run("Generating answer...", async () => {
      let id = activeId;

      if (!id) {
        const data = await client.json(
          "/api/sessions",
          { method: "POST" }
        );

        id = data.session_id;

        if (!id) {
          throw new Error("Session creation failed");
        }

        setActiveId(id);

        setSessions(previous => [
          { session_id: id },
          ...previous
        ]);
      }

      setQuestion("");

      setTurns(previous => [
        ...previous,
        {
          question: text,
          answer: "",
          sources: []
        }
      ]);

      try {
        await streamChat(
          client,
          {
            question: text,
            session_id: id,
            mode: "normal",
            force_rewrite: false
          },
          (event, data) => {
            if (event === "metadata") {
              updateLastTurn(item => ({
                ...item,
                sources: data.sources || []
              }));
            }

            if (event === "token") {
              updateLastTurn(item => ({
                ...item,
                answer: item.answer + (data.text || "")
              }));
            }

            if (event === "done") {
              updateLastTurn(item => ({
                ...item,
                latency: data.latency
              }));
            }
          }
        );
      } catch (error) {
        updateLastTurn(item => ({
          ...item,
          incomplete: true
        }));

        throw error;
      }
    });
  }

  return (
    <div className="workspace">
      <aside className="sidebar">
        <h2>KnowSphere</h2>

        <button onClick={newChat} disabled={!!busy}>
          + New chat
        </button>

        <section className="sidebar-section">
          <h3>Conversations</h3>

          {!sessions.length && (
            <p className="sidebar-hint">No conversations</p>
          )}

          {sessions.map(item => (
            <div
              className="sidebar-item"
              key={item.session_id}
            >
              <button
                className={
                  activeId === item.session_id
                    ? "item-button selected"
                    : "item-button"
                }
                disabled={!!busy}
                onClick={() => openChat(item.session_id)}
              >
                {item.title ||
                  `Chat ${item.session_id.slice(0, 8)}`}
              </button>

              <button
                className="delete-button"
                disabled={!!busy}
                onClick={() => deleteChat(item.session_id)}
                aria-label="Delete conversation"
              >
                ×
              </button>
            </div>
          ))}
        </section>

        <section className="documents">
          <h3>Documents</h3>

          <input
            ref={fileInput}
            type="file"
            accept=".pdf,.txt,.csv,.docx"
            disabled={!!busy}
            onChange={e =>
              setFile(e.target.files?.[0] || null)
            }
          />

          <small className="sidebar-hint">
            PDF, TXT, CSV, DOCX · Max 10 MB
          </small>

          <button
            disabled={!!busy || !file}
            onClick={uploadDocument}
          >
            Upload document
          </button>

          <button
            className="secondary"
            disabled={!!busy}
            onClick={refreshDocuments}
          >
            Refresh documents
          </button>

          {documents.map(doc => (
            <div
              className="sidebar-item"
              key={doc.document_id}
            >
              <div className="document-info">
                <strong>{doc.file_name}</strong>

                <small>
                  {doc.status} · {doc.chunk_count} chunks
                </small>
              </div>

              <button
                className="delete-button"
                disabled={!!busy}
                onClick={() =>
                  deleteDocument(doc.document_id)
                }
                aria-label="Delete document"
              >
                ×
              </button>
            </div>
          ))}
        </section>

        <div className="account">
          <strong>{user.name}</strong>
          <span>{user.role}</span>

          <button
            className="secondary"
            disabled={!!busy}
            onClick={() => run("Signing out...", onLogout)}
          >
            Logout
          </button>
        </div>
      </aside>

      <main className="chat-panel">
        <header className="chat-header">
          Knowledge Assistant
        </header>

        <section className="chat-body">
          {!turns.length && (
            <div className="empty-state">
              <h1>Ask your knowledge base</h1>

              <p>
                Upload documents and ask questions about them.
              </p>
            </div>
          )}

          {turns.map((turn, index) => (
            <div className="chat-turn" key={index}>
              <div className="user-message">
                {turn.question}
              </div>

              <div className="assistant-message">
                {turn.answer ||
                  (turn.incomplete
                    ? "No answer received."
                    : "Thinking...")}

                {turn.incomplete && (
                  <p className="error">
                    Incomplete response
                  </p>
                )}

                <Sources sources={turn.sources} />

                {typeof turn.latency === "number" && (
                  <small className="muted">
                    {turn.latency.toFixed(2)} seconds
                  </small>
                )}
              </div>
            </div>
          ))}

          <div ref={chatEnd} />
        </section>

        <form className="composer" onSubmit={sendQuestion}>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          {notice && (
            <p className="notice">{notice}</p>
          )}

          {busy && (
            <p className="muted" role="status">
              {busy}
            </p>
          )}

          <div className="composer-row">
            <textarea
              value={question}
              placeholder="Ask a question..."
              onChange={e => setQuestion(e.target.value)}
              maxLength={2000}
              rows={2}
              required
            />

            <button
              type="submit"
              disabled={!!busy || !question.trim()}
            >
              Send
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}

export default function App() {
  const [session, setSession] = useState(null);
  const [notice, setNotice] = useState("");

  async function login(tokens) {
    const client = createApiClient(tokens, () => {
      setNotice("Session expired. Please login again.");
      setSession(null);
    });

    const user = await client.json("/api/auth/me");

    setSession({ user, client });
    setNotice("");
  }

  async function logout() {
    try {
      await session.client.logout();
      setNotice("");
    } catch {
      setNotice(
        "Signed out locally. Server logout was not confirmed."
      );
    } finally {
      setSession(null);
    }
  }

  if (!session) {
    return (
      <AuthPage
        onLogin={login}
        notice={notice}
      />
    );
  }

  return (
    <Workspace
      session={session}
      onLogout={logout}
    />
  );
}