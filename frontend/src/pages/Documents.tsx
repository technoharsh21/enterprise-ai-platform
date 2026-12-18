import { ChangeEvent, useEffect, useState } from "react";
import {
  FileText,
  FolderOpen,
  RefreshCw,
  Scissors,
  Trash2,
  UploadCloud,
} from "lucide-react";

import { api, getApiError } from "../lib/api";
import type { DocumentItem } from "../types";
import {
  Button,
  Card,
  Empty,
  ErrorBanner,
  PageHeader,
  Spinner,
  Status,
} from "../components/ui";

const ACTIVE_STATUSES = ["uploaded", "processing", "processed"];

function isActive(status: string) {
  return ACTIVE_STATUSES.includes(status.toLowerCase());
}

export default function Documents() {
  const [items, setItems] = useState<DocumentItem[]>([]);
  const [busy, setBusy] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<DocumentItem | null>(null);
  const [detail, setDetail] = useState<any>(null);
  const [working, setWorking] = useState("");

  const load = async (showLoading = true) => {
    if (showLoading) {
      setBusy(true);
    }

    try {
      const { data } = await api.get<DocumentItem[]>("/api/documents/");
      setItems(data);
      setError("");
    } catch (error) {
      setError(getApiError(error));
    } finally {
      if (showLoading) {
        setBusy(false);
      }
    }
  };

  useEffect(() => {
    load();
  }, []);

  // Poll only while at least one document is being processed.
  useEffect(() => {
    const hasActiveDocuments = items.some((item) => isActive(item.status));

    if (!hasActiveDocuments) {
      return;
    }

    const interval = window.setInterval(() => {
      load(false);
    }, 3000);

    return () => window.clearInterval(interval);
  }, [items]);

  // Keep the selected document status synchronized with the list.
  useEffect(() => {
    if (!selected) {
      return;
    }

    const latest = items.find((item) => item.id === selected.id);

    if (latest && latest.status !== selected.status) {
      setSelected(latest);
    }
  }, [items]);

  // Load extracted content when the selected document becomes available.
  useEffect(() => {
    if (!selected || !["processed", "completed"].includes(selected.status)) {
      return;
    }

    if (detail) {
      return;
    }

    let cancelled = false;

    api
      .get(`/api/documents/${selected.id}/content`)
      .then(({ data }) => {
        if (!cancelled) {
          setDetail(data);
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setError(getApiError(error));
        }
      });

    return () => {
      cancelled = true;
    };
  }, [selected, detail]);

  const upload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    setUploading(true);
    setError("");
    setDetail(null);

    try {
      const body = new FormData();
      body.append("file", file);

      const { data } = await api.post<DocumentItem>("/api/documents/", body, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });

      setSelected(data);
      await load();
    } catch (error) {
      setError(getApiError(error));
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const action = async (id: number, kind: "chunk" | "embed") => {
    setWorking(kind);
    setError("");
    setDetail(null);

    try {
      const { data } = await api.post(`/api/documents/${id}/${kind}`);

      setDetail(data);
      setSelected(items.find((item) => item.id === id) ?? null);

      await load(false);
    } catch (error) {
      setError(getApiError(error));
    } finally {
      setWorking("");
    }
  };

  const open = (document: DocumentItem) => {
    setSelected(document);
    setDetail(null);
    setError("");

    if (document.status === "failed") {
      setError(
        "Document processing failed. Check the backend logs for details.",
      );
    }
  };

  const remove = async (id: number) => {
    if (!confirm("Delete this document? This cannot be undone.")) {
      return;
    }

    try {
      await api.delete(`/api/documents/${id}`);

      setItems((current) => current.filter((document) => document.id !== id));

      if (selected?.id === id) {
        setSelected(null);
        setDetail(null);
      }
    } catch (error) {
      setError(getApiError(error));
    }
  };

  return (
    <>
      <PageHeader
        title="Documents"
        subtitle="Upload, process and inspect the documents that power your AI knowledge base."
        action={
          <label className="btn primary upload-label">
            <UploadCloud size={16} />
            {uploading ? "Uploading..." : "Upload document"}

            <input
              type="file"
              hidden
              accept=".pdf,.docx"
              onChange={upload}
              disabled={uploading}
            />
          </label>
        }
      />

      <ErrorBanner message={error} />

      <Card>
        <div className="card-heading">
          <div>
            <h3>Document library</h3>
            <p>{items.length} files in your workspace</p>
          </div>

          <Button variant="secondary" onClick={() => load()} busy={busy}>
            <RefreshCw size={15} />
            Refresh
          </Button>
        </div>

        {busy ? (
          <Spinner />
        ) : items.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Document</th>
                  <th>File size</th>
                  <th>Status</th>
                  <th>Uploaded</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {items.map((document) => (
                  <tr key={document.id}>
                    <td>
                      <div className="doc-cell">
                        <div className="file-icon">
                          <FileText size={17} />
                        </div>

                        <div>
                          <b>{document.original_filename}</b>
                          <small>{document.content_type}</small>
                        </div>
                      </div>
                    </td>

                    <td>{(document.file_size / 1024).toFixed(1)} KB</td>

                    <td>
                      <Status value={document.status} />
                    </td>

                    <td>
                      {new Date(document.created_at).toLocaleDateString()}
                    </td>

                    <td>
                      <div className="table-actions">
                        <button
                          title="View content"
                          onClick={() => open(document)}
                        >
                          <FolderOpen size={16} />
                        </button>

                        <button
                          title="Create chunks"
                          disabled={isActive(document.status)}
                          onClick={() => action(document.id, "chunk")}
                        >
                          <Scissors size={16} />
                        </button>

                        <button
                          title="Generate embeddings"
                          disabled={isActive(document.status)}
                          onClick={() => action(document.id, "embed")}
                        >
                          <RefreshCw size={16} />
                        </button>

                        <button
                          title="Delete"
                          className="danger-text"
                          onClick={() => remove(document.id)}
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty
            title="No documents uploaded"
            detail="Upload a PDF or DOCX file to start building your knowledge base."
          />
        )}
      </Card>

      {selected && (
        <Card className="detail-card">
          <div className="card-heading">
            <div>
              <h3>{selected.original_filename}</h3>
              <p>Document processing result</p>
            </div>

            <Button
              variant="ghost"
              onClick={() => {
                setSelected(null);
                setDetail(null);
              }}
            >
              Close
            </Button>
          </div>

          <div className="detail-meta">
            <Status value={selected.status} />

            {working && <span>Running {working}...</span>}

            {detail?.total_chunks !== undefined && (
              <span>{detail.total_chunks} chunks created</span>
            )}
          </div>

          {detail?.extracted_text ? (
            <pre className="content-preview">{detail.extracted_text}</pre>
          ) : selected.status === "failed" ? (
            <p className="muted">
              Processing failed. Please check the backend logs.
            </p>
          ) : isActive(selected.status) ? (
            <p className="muted">
              Your document is being processed. This panel will update
              automatically when content becomes available.
            </p>
          ) : detail ? (
            <pre className="content-preview">
              {JSON.stringify(detail, null, 2)}
            </pre>
          ) : (
            <p className="muted">
              No extracted content is available for this document.
            </p>
          )}
        </Card>
      )}
    </>
  );
}
