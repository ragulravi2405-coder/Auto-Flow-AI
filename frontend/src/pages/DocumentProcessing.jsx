import React, { useState, useEffect, useCallback, useRef } from "react";
import {
  SectionHeader,
  Button,
  Badge,
  SearchInput,
  SelectFilter,
  EmptyState,
  Spinner,
} from "../components/common/index.jsx";
import api from "../services/api";
import { STATUS_COLORS } from "../utils/helpers";

const DOC_TYPES = [
  { value: "Invoice", label: "Invoice" },
  { value: "Contract", label: "Contract" },
  { value: "Report", label: "Report" },
  { value: "Receipt", label: "Receipt" },
  { value: "Proposal", label: "Proposal" },
  { value: "Other", label: "Other" },
];
const DOC_ICONS = {
  Invoice: "🧾",
  Contract: "📋",
  Report: "📊",
  Receipt: "🧾",
  Proposal: "📝",
  Other: "📄",
};

export default function DocumentProcessing() {
  const fileInputRef = useRef(null);
  const detailRef = useRef(null);
  const [documents, setDocuments] = useState([]);
  const [search, setSearch] = useState("");
  const [docType, setDocType] = useState("");
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");

  const fetchDocuments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/documents", { params: { page_size: 100 } });
      const items = data.items || [];
      setDocuments(items);
      setSelected((prev) => {
        if (!prev) return items[0] || null;
        return items.find((i) => i.id === prev.id) || items[0] || null;
      });
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load documents from MongoDB.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const showToast = (msg) => {
    setFeedback(msg);
    setTimeout(() => setFeedback(""), 4000);
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post("/documents/upload?auto_process=true", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDocuments((prev) => [data, ...prev]);
      setSelected(data);
      showToast(`Uploaded "${data.filename}" & extracted fields via ${data.ai_provider || "AI"}!`);
    } catch (err) {
      setError(err?.response?.data?.detail || "PDF upload failed. Ensure it is a valid PDF under 10 MB.");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleReprocess = async () => {
    if (!selected) return;
    setProcessing(true);
    setError("");
    try {
      const { data } = await api.post(`/documents/${selected.id}/process`);
      setDocuments((prev) => prev.map((d) => (d.id === data.id ? data : d)));
      setSelected(data);
      showToast(`Re-processed "${data.filename}" with ${data.ai_provider || "AI"}.`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Document processing failed.");
    } finally {
      setProcessing(false);
    }
  };

  const handleExportJson = () => {
    if (!selected) return;
    const blob = new Blob([JSON.stringify(selected, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${selected.filename.replace(/\.pdf$/i, "")}_extracted.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const filtered = documents.filter(
    (d) =>
      (!docType || d.document_type === docType) &&
      (!search || d.filename.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div className="space-y-6">
      <input
        ref={fileInputRef}
        type="file"
        accept="application/pdf,.pdf"
        className="hidden"
        onChange={handleFileChange}
      />

      {feedback && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-3 text-sm text-emerald-800">
          ✅ {feedback}
        </div>
      )}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Documents", value: documents.length, color: "bg-violet-50 text-violet-700" },
          {
            label: "Processed",
            value: documents.filter((d) => d.status === "Processed").length,
            color: "bg-emerald-50 text-emerald-700",
          },
          {
            label: "Invoices",
            value: documents.filter((d) => d.document_type === "Invoice").length,
            color: "bg-amber-50 text-amber-700",
          },
          {
            label: "Pending",
            value: documents.filter((d) => d.status === "Uploaded").length,
            color: "bg-blue-50 text-blue-700",
          },
        ].map((s) => (
          <div key={s.label} className={`rounded-xl p-4 border border-slate-200 ${s.color}`}>
            <p className="text-xs font-medium opacity-80">{s.label}</p>
            <p className="text-2xl font-bold mt-1">{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Document list */}
        <div className="lg:col-span-1 bg-white border border-slate-200 rounded-xl shadow-sm">
          <div className="p-4 border-b border-slate-100">
            <SectionHeader
              title="Documents"
              action={
                <Button
                  size="sm"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                >
                  {uploading ? "Uploading…" : "+ Upload PDF"}
                </Button>
              }
            />
            <div className="space-y-2">
              <SearchInput value={search} onChange={setSearch} placeholder="Search documents…" />
              <SelectFilter value={docType} onChange={setDocType} options={DOC_TYPES} placeholder="All types" />
            </div>
          </div>

          <div className="divide-y divide-slate-100 max-h-[340px] lg:max-h-[540px] overflow-y-auto">
            {loading ? (
              <div className="flex justify-center py-12">
                <Spinner />
              </div>
            ) : filtered.length === 0 ? (
              <EmptyState icon="📄" title="No PDFs uploaded yet" description="Click + Upload PDF to extract text & invoice data with Groq AI." />
            ) : (
              filtered.map((doc) => (
                <button
                  key={doc.id}
                  type="button"
                  onClick={() => {
                    setSelected(doc);
                    if (window.innerWidth < 1024) {
                      setTimeout(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
                    }
                  }}
                  className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                    selected?.id === doc.id ? "bg-indigo-50 border-l-2 border-indigo-500" : ""
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <span className="text-xl">{DOC_ICONS[doc.document_type] || "📄"}</span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-800 truncate">{doc.filename}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge className={STATUS_COLORS[doc.status]}>{doc.status}</Badge>
                        <span className="text-[10px] text-slate-400">{doc.document_type}</span>
                      </div>
                    </div>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Document detail */}
        <div ref={detailRef} className="lg:col-span-2 bg-white border border-slate-200 rounded-xl shadow-sm min-w-0">
          {!selected ? (
            <div className="flex items-center justify-center h-64">
              <EmptyState icon="📄" title="Select or upload a PDF" description="Upload a PDF invoice, contract, or report to extract structured fields." />
            </div>
          ) : (
            <div className="p-4 sm:p-6 space-y-5">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3 min-w-0">
                  <span className="text-3xl flex-shrink-0">{DOC_ICONS[selected.document_type] || "📄"}</span>
                  <div className="min-w-0">
                    <h3 className="text-base font-semibold text-slate-900 break-words">{selected.filename}</h3>
                    <div className="flex flex-wrap gap-2 mt-2 items-center">
                      <Badge className={STATUS_COLORS[selected.status]}>{selected.status}</Badge>
                      <Badge className="bg-violet-100 text-violet-700 border-violet-200">
                        {selected.document_type}
                      </Badge>
                      {selected.ai_provider && (
                        <Badge className="bg-indigo-50 text-indigo-700 border-indigo-200">
                          AI: {selected.ai_provider}
                        </Badge>
                      )}
                      <span className="text-xs text-slate-500">
                        {Math.max(1, Math.round((selected.file_size || 0) / 1024))} KB · {selected.page_count} page
                        {selected.page_count !== 1 ? "s" : ""}
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              {selected.summary && (
                <div className="bg-indigo-50 border border-indigo-100 rounded-lg p-4">
                  <p className="text-xs font-semibold text-indigo-700 mb-1">🤖 Groq AI Summary</p>
                  <p className="text-sm text-indigo-900">{selected.summary}</p>
                </div>
              )}

              {selected.extracted_fields && Object.keys(selected.extracted_fields).length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3">
                    Extracted Fields
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {Object.entries(selected.extracted_fields)
                      .filter(([_, v]) => v !== null && v !== undefined && v !== "" && !Array.isArray(v))
                      .map(([key, val]) => (
                        <div key={key} className="bg-slate-50 rounded-lg p-3">
                          <p className="text-[10px] text-slate-500 uppercase font-medium">
                            {key.replace(/_/g, " ")}
                          </p>
                          <p className="text-sm font-semibold text-slate-800 mt-0.5">{String(val)}</p>
                        </div>
                      ))}
                  </div>
                </div>
              )}

              {selected.raw_text && (
                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                    Extracted Raw Text
                  </p>
                  <div className="bg-slate-50 rounded-lg p-3 text-xs text-slate-700 max-h-40 overflow-y-auto whitespace-pre-wrap font-mono">
                    {selected.raw_text}
                  </div>
                </div>
              )}

              <div className="pt-2 border-t border-slate-100 flex flex-wrap gap-2">
                <Button size="sm" onClick={handleReprocess} disabled={processing}>
                  {processing ? "Processing with Groq AI…" : "🔄 Re-process Document"}
                </Button>
                <Button size="sm" variant="secondary" onClick={handleExportJson}>
                  📥 Export Extracted JSON
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
