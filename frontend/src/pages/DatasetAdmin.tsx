import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '@/services/api';
import { Upload, RefreshCw, Trash2, Eye, CheckCircle2, AlertTriangle, X, Sliders, Download, ExternalLink, GitMerge } from 'lucide-react';

export const DatasetAdmin: React.FC = () => {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  // Upload / Replace Modal State
  const [showUploadModal, setShowUploadModal] = useState<boolean>(false);
  const [editingDataset, setEditingDataset] = useState<any>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [sourceName, setSourceName] = useState('');
  const [referenceYear, setReferenceYear] = useState('2025-26');
  const [category, setCategory] = useState('School Education');
  const [requiredCols, setRequiredCols] = useState('');

  const [previewResult, setPreviewResult] = useState<any>(null);
  const [previewing, setPreviewing] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);

  // Registered Dataset Preview Modal
  const [inspectData, setInspectData] = useState<any>(null);
  // Delete Confirmation Modal
  const [deleteTarget, setDeleteTarget] = useState<any>(null);

  // Interactive ETL Modal State
  const [etlDataset, setEtlDataset] = useState<any>(null);
  const [etlPreview, setEtlPreview] = useState<any>(null);
  const [etlImputeStrategy, setEtlImputeStrategy] = useState<string>('median');
  const [etlOutlierMethod, setEtlOutlierMethod] = useState<string>('iqr_clip');
  const [etlScaleType, setEtlScaleType] = useState<string>('standard');
  const [etlStandardizeNames, setEtlStandardizeNames] = useState<boolean>(true);
  const [etlConvertCol, setEtlConvertCol] = useState<string>('');
  const [etlConvertType, setEtlConvertType] = useState<string>('numeric');
  const [etlRunning, setEtlRunning] = useState<boolean>(false);
  const [etlResult, setEtlResult] = useState<any>(null);

  // Combine Datasets Modal State
  const [showCombineModal, setShowCombineModal] = useState<boolean>(false);
  const [combineLeftId, setCombineLeftId] = useState<number>(0);
  const [combineRightId, setCombineRightId] = useState<number>(0);
  const [combineJoinKey, setCombineJoinKey] = useState<string>('state_name');
  const [combineHow, setCombineHow] = useState<string>('inner');
  const [combineOutputName, setCombineOutputName] = useState<string>('Combined State Analytics');
  const [combining, setCombining] = useState<boolean>(false);
  const [combineResult, setCombineResult] = useState<any>(null);

  useEffect(() => {
    loadDatasets();
  }, []);

  const loadDatasets = () => {
    setLoading(true);
    setError(null);
    api.getDatasets()
      .then((res) => {
        setDatasets(res || []);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load datasets.');
        setLoading(false);
      });
  };

  const openNewUpload = () => {
    setEditingDataset(null);
    setSelectedFile(null);
    setPreviewResult(null);
    setTitle('');
    setDescription('');
    setSourceName('');
    setReferenceYear('2025-26');
    setCategory('School Education');
    setRequiredCols('');
    setError(null);
    setShowUploadModal(true);
  };

  const openEditDataset = (ds: any) => {
    setEditingDataset(ds);
    setSelectedFile(null);
    setPreviewResult(null);
    setTitle(ds.title || '');
    setDescription(ds.provenance_notes || '');
    setSourceName(ds.source_name || '');
    setReferenceYear(ds.collection_date || '');
    setCategory(ds.category || 'Official Statistics');
    setRequiredCols('');
    setError(null);
    setShowUploadModal(true);
  };

  const handlePreviewFile = async (file: File | null) => {
    setSelectedFile(file);
    setPreviewResult(null);
    setError(null);
    if (!file) return;

    setPreviewing(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      if (requiredCols.trim()) fd.append('required_columns', requiredCols.trim());
      const res = await api.previewDatasetUpload(fd);
      setPreviewResult(res);
      if (!title && file.name) {
        setTitle(file.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' '));
      }
    } catch (err: any) {
      setError(err.message || 'File validation failed.');
    } finally {
      setPreviewing(false);
    }
  };

  const handleSaveDataset = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setStatusMessage(null);

    try {
      const fd = new FormData();
      fd.append('title', title);
      fd.append('description', description);
      fd.append('source_name', sourceName || 'Uploaded Official Dataset');
      fd.append('reference_year', referenceYear || '2025-26');
      fd.append('category', category || 'Education');
      if (requiredCols.trim()) fd.append('required_columns', requiredCols.trim());

      if (editingDataset) {
        if (selectedFile) fd.append('file', selectedFile);
        const updated = await api.updateDataset(editingDataset.id, fd);
        setStatusMessage(`Updated '${updated.title}' to version ${updated.version}.`);
      } else {
        if (!selectedFile) {
          setError('Please select a CSV or Excel file to upload.');
          setSubmitting(false);
          return;
        }
        fd.append('file', selectedFile);
        const created = await api.uploadDataset(fd);
        setStatusMessage(`Uploaded '${created.title}' (${created.row_count} rows, v${created.version}).`);
      }

      setShowUploadModal(false);
      loadDatasets();
    } catch (err: any) {
      setError(err.message || 'Failed to save dataset.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleInspectExisting = async (ds: any) => {
    setError(null);
    try {
      const res = await api.previewRegisteredDataset(ds.id, 15);
      setInspectData(res);
    } catch (err: any) {
      setError(err.message || 'Unable to preview dataset.');
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setError(null);
    try {
      await api.deleteDataset(deleteTarget.id);
      setStatusMessage(`Deleted dataset '${deleteTarget.title}'.`);
      setDeleteTarget(null);
      loadDatasets();
    } catch (err: any) {
      setError(err.message || 'Failed to delete dataset.');
      setDeleteTarget(null);
    }
  };

  const openEtlModal = async (ds: any) => {
    setEtlDataset(ds);
    setEtlResult(null);
    setEtlPreview(null);
    setEtlConvertCol('');
    setError(null);
    try {
      const prev = await api.previewETL(ds.dataset_key, ds.id);
      setEtlPreview(prev);
    } catch (err: any) {
      setError(err.message || 'ETL preview not available for this dataset format.');
      setEtlDataset(null);
    }
  };

  const handleRunEtl = async () => {
    if (!etlDataset || !etlPreview) return;
    setEtlRunning(true);
    setError(null);
    try {
      const numCols = Object.keys(etlPreview.profile?.numeric_summary || {}).slice(0, 8);
      const catCols = (etlPreview.columns || []).filter((c: string) => !numCols.includes(c) && !['id', 'year'].includes(c)).slice(0, 2);
      const res = await api.runETL({
        dataset_id: etlDataset.id,
        dataset_name: etlDataset.dataset_key,
        remove_duplicates: true,
        standardize_names: etlStandardizeNames,
        type_conversions: etlConvertCol ? { [etlConvertCol]: etlConvertType } : undefined,
        imputation: numCols.length ? [{ columns: numCols, strategy: etlImputeStrategy }] : [],
        outliers: numCols.length ? [{ columns: numCols, method: etlOutlierMethod, threshold: 1.5 }] : [],
        encoding: catCols.length ? { columns: catCols, method: 'frequency' } : undefined,
        scaling: numCols.length ? { columns: numCols, type: etlScaleType } : undefined,
        save_cleaned: true,
      });
      setEtlResult(res);
      setStatusMessage(
        `ETL completed for '${etlDataset.title}': ${res.rows_before} -> ${res.rows_after} rows, ${res.missing_imputed_count} imputed, ${res.outliers_handled_count} outliers clipped.`
      );
      loadDatasets();
    } catch (err: any) {
      setError(err.message || 'ETL execution failed.');
    } finally {
      setEtlRunning(false);
    }
  };

  const tabularDatasets = datasets.filter((d) => /\.(csv|xlsx|xls)$/i.test(String(d.file_path || '')));

  const openCombineModal = () => {
    setCombineResult(null);
    setError(null);
    if (tabularDatasets.length >= 2) {
      setCombineLeftId(tabularDatasets[0].id);
      setCombineRightId(tabularDatasets[1].id);
    }
    setShowCombineModal(true);
  };

  const handleCombineDatasets = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!combineLeftId || !combineRightId) return;
    setCombining(true);
    setError(null);
    try {
      const res = await api.combineETLDatasets({
        left_dataset_id: combineLeftId,
        right_dataset_id: combineRightId,
        join_key: combineJoinKey,
        how: combineHow,
        output_name: combineOutputName,
      });
      setCombineResult(res);
      setStatusMessage(`Combined '${res.title}' (${res.rows_after} rows × ${res.column_count} cols).`);
      loadDatasets();
    } catch (err: any) {
      setError(err.message || 'Dataset merge failed.');
    } finally {
      setCombining(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="text-xs text-slate-500">
          <strong className="text-navy-900">{datasets.length}</strong> registered datasets
        </span>
        <div className="flex items-center gap-2">
          <button
            onClick={openCombineModal}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-navy-900 bg-white border border-slate-300 hover:bg-slate-50 cursor-pointer"
          >
            <GitMerge className="w-3.5 h-3.5 text-teal-700" />
            <span>Combine Datasets</span>
          </button>
          <button
            onClick={openNewUpload}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 cursor-pointer"
          >
            <Upload className="w-3.5 h-3.5" />
            <span>Upload Dataset</span>
          </button>
        </div>
      </div>

      {statusMessage && (
        <div className="p-2.5 rounded bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center justify-between">
          <span>{statusMessage}</span>
          <button onClick={() => setStatusMessage(null)} className="text-emerald-700 hover:text-emerald-900 cursor-pointer">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {error && !showUploadModal && (
        <div className="p-2.5 rounded bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>
      )}

      <div className="bg-white rounded-lg border border-slate-200 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
            <tr>
              <th className="py-2.5 px-3">Dataset Name</th>
              <th className="py-2.5 px-3">Category</th>
              <th className="py-2.5 px-3">Year</th>
              <th className="py-2.5 px-3">Version</th>
              <th className="py-2.5 px-3 text-right">Rows x Cols</th>
              <th className="py-2.5 px-3 text-center">Status</th>
              <th className="py-2.5 px-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-slate-700">
            {loading ? (
              <tr><td colSpan={7} className="py-8 text-center text-slate-400">Loading datasets...</td></tr>
            ) : (
              datasets.map((ds) => (
                <tr key={ds.id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3">
                    <div className="font-semibold text-navy-900">{ds.title}</div>
                    <div className="text-[11px] text-slate-400 truncate max-w-xs">{ds.source_name}</div>
                  </td>
                  <td className="py-2.5 px-3 text-slate-600">{ds.category || 'Official Statistics'}</td>
                  <td className="py-2.5 px-3 text-slate-600">{ds.collection_date}</td>
                  <td className="py-2.5 px-3 font-mono text-[11px]">v{ds.version}</td>
                  <td className="py-2.5 px-3 text-right font-mono">
                    {(ds.row_count ?? 0).toLocaleString('en-IN')} × {ds.column_count}
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                        ds.status === 'Active'
                          ? 'bg-blue-50 text-blue-700 border border-blue-200'
                          : 'bg-slate-100 text-slate-600 border border-slate-200'
                      }`}
                    >
                      {ds.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    <div className="inline-flex items-center gap-2">
                      <button
                        onClick={() => handleInspectExisting(ds)}
                        title="Preview rows"
                        className="p-1 text-slate-500 hover:text-navy-900 cursor-pointer"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => openEtlModal(ds)}
                        title="Run ETL cleaning & preprocessing"
                        className="p-1 text-teal-700 hover:text-teal-900 cursor-pointer"
                      >
                        <Sliders className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => openEditDataset(ds)}
                        title="Update or replace file"
                        className="p-1 text-blue-700 hover:text-blue-900 cursor-pointer"
                      >
                        <RefreshCw className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setDeleteTarget(ds)}
                        title="Delete dataset"
                        className="p-1 text-red-600 hover:text-red-800 cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Upload / Update Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-3xl w-full max-h-[90vh] overflow-y-auto p-5 shadow-lg space-y-4">
            <div className="flex items-center justify-between pb-2.5 border-b border-slate-100">
              <h3 className="text-sm font-bold text-navy-900">
                {editingDataset ? `Update Dataset: ${editingDataset.title}` : 'Upload & Validate Dataset (CSV / Excel)'}
              </h3>
              <button onClick={() => setShowUploadModal(false)} className="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            {error && (
              <div className="p-2.5 rounded bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>
            )}

            <form onSubmit={handleSaveDataset} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Dataset Name *</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5"
                    placeholder="e.g., UDISE+ District Supplement 2025-26"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Source Organization</label>
                  <input
                    type="text"
                    value={sourceName}
                    onChange={(e) => setSourceName(e.target.value)}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5"
                    placeholder="e.g., Ministry of Education"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Reference Year</label>
                  <input
                    type="text"
                    value={referenceYear}
                    onChange={(e) => setReferenceYear(e.target.value)}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5"
                    placeholder="2025-26"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Category</label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white"
                  >
                    <option value="School Education">School Education</option>
                    <option value="Higher Education">Higher Education</option>
                    <option value="Demographics & Labour">Demographics &amp; Labour</option>
                    <option value="Scholarships">Scholarships</option>
                    <option value="Official Statistics">Official Statistics</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block font-medium text-slate-700 mb-1">Description</label>
                <input
                  type="text"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full border border-slate-300 rounded px-2.5 py-1.5"
                  placeholder="Scope and indicators included..."
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">
                    {editingDataset ? 'Replacement File (Optional .csv, .xlsx, .xls)' : 'Dataset File (.csv, .xlsx, .xls) *'}
                  </label>
                  <input
                    type="file"
                    accept=".csv,.xlsx,.xls"
                    onChange={(e) => handlePreviewFile(e.target.files?.[0] || null)}
                    className="w-full text-xs border border-slate-300 rounded p-1.5 bg-slate-50"
                  />
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Required Columns (Optional, comma-separated)</label>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={requiredCols}
                      onChange={(e) => setRequiredCols(e.target.value)}
                      className="flex-1 border border-slate-300 rounded px-2.5 py-1.5"
                      placeholder="state_name, district_name"
                    />
                    {selectedFile && (
                      <button
                        type="button"
                        onClick={() => handlePreviewFile(selectedFile)}
                        className="px-2.5 py-1 border border-slate-300 rounded bg-slate-50 hover:bg-slate-100 cursor-pointer"
                      >
                        Validate
                      </button>
                    )}
                  </div>
                </div>
              </div>

              {previewing && <div className="text-xs text-slate-500 py-2">Validating file &amp; detecting quality issues...</div>}

              {previewResult && (
                <div className="border border-slate-200 rounded-md p-3 bg-slate-50 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 font-semibold">
                      {previewResult.validation_passed ? (
                        <span className="text-emerald-700 inline-flex items-center gap-1">
                          <CheckCircle2 className="w-4 h-4" /> Validation Passed
                        </span>
                      ) : (
                        <span className="text-red-700 inline-flex items-center gap-1">
                          <AlertTriangle className="w-4 h-4" /> {previewResult.validation_errors.join('; ')}
                        </span>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-3 text-[11px] text-slate-600">
                      <span>Rows: <b>{previewResult.row_count}</b></span>
                      <span>Cols: <b>{previewResult.column_count}</b></span>
                      <span>Missing Cells: <b>{previewResult.missing_cells}</b></span>
                      <span>Duplicates: <b>{previewResult.duplicate_rows}</b></span>
                      <span>Invalid Entries: <b>{previewResult.invalid_entries}</b></span>
                    </div>
                  </div>

                  {previewResult.invalid_details?.length > 0 && (
                    <div className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded p-2">
                      {previewResult.invalid_details.join(' ')}
                    </div>
                  )}

                  {previewResult.preview_rows?.length > 0 && (
                    <div className="overflow-x-auto max-h-48 bg-white border border-slate-200 rounded">
                      <table className="w-full text-left text-[11px]">
                        <thead className="bg-slate-100 text-slate-600 sticky top-0">
                          <tr>
                            {previewResult.columns.slice(0, 8).map((c: string) => (
                              <th key={c} className="py-1.5 px-2 font-semibold">{c}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {previewResult.preview_rows.slice(0, 6).map((row: any, idx: number) => (
                            <tr key={idx}>
                              {previewResult.columns.slice(0, 8).map((c: string) => (
                                <td key={c} className="py-1 px-2 text-slate-700 truncate max-w-[140px]">
                                  {row[c] === null || row[c] === undefined ? '—' : String(row[c])}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="px-3 py-1.5 rounded text-slate-600 hover:bg-slate-100 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting || (previewResult && !previewResult.validation_passed)}
                  className="px-4 py-1.5 rounded font-semibold text-white bg-navy-900 hover:bg-navy-800 disabled:opacity-50 cursor-pointer"
                >
                  {submitting ? 'Processing...' : editingDataset ? 'Save Update' : 'Import Dataset'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Inspect Registered Dataset Modal */}
      {inspectData && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-4xl w-full max-h-[85vh] flex flex-col p-5 shadow-lg">
            <div className="flex items-center justify-between pb-2.5 border-b border-slate-100 mb-3">
              <div>
                <h3 className="text-sm font-bold text-navy-900">{inspectData.title}</h3>
                <span className="text-[11px] text-slate-500">Version {inspectData.version} · Sample Preview</span>
              </div>
              <button onClick={() => setInspectData(null)} className="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="overflow-auto flex-1 border border-slate-200 rounded">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 sticky top-0">
                  <tr>
                    {(inspectData.columns || []).slice(0, 10).map((col: string) => (
                      <th key={col} className="py-2 px-2.5 font-semibold text-slate-600">{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(inspectData.rows || []).map((row: any, i: number) => (
                    <tr key={i} className="hover:bg-slate-50">
                      {(inspectData.columns || []).slice(0, 10).map((col: string) => (
                        <td key={col} className="py-1.5 px-2.5 text-slate-700 truncate max-w-[160px]">
                          {row[col] === null || row[col] === undefined ? '—' : String(row[col])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ETL Cleaning & Preprocessing Modal */}
      {etlDataset && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-2xl w-full max-h-[90vh] flex flex-col overflow-hidden shadow-lg">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
              <div>
                <h3 className="text-sm font-bold text-navy-900">ETL Cleaning &amp; Preprocessing — {etlDataset.title}</h3>
                <p className="text-[11px] text-slate-500">Original archive files remain untouched; cleaned copy is exported separately.</p>
              </div>
              <button onClick={() => setEtlDataset(null)} className="text-slate-400 hover:text-navy-900 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 overflow-y-auto space-y-4 text-xs">
              {etlPreview && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-slate-50 p-3 rounded border border-slate-200">
                  <div><span className="text-slate-400 block text-[10px]">Rows</span><b className="text-navy-900">{etlPreview.profile?.total_rows}</b></div>
                  <div><span className="text-slate-400 block text-[10px]">Columns</span><b className="text-navy-900">{etlPreview.profile?.total_columns}</b></div>
                  <div><span className="text-slate-400 block text-[10px]">Missing Cells</span><b className="text-amber-700">{etlPreview.profile?.total_nulls}</b></div>
                  <div><span className="text-slate-400 block text-[10px]">Duplicate Rows</span><b className="text-navy-900">{etlPreview.profile?.duplicate_rows}</b></div>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block font-medium text-slate-600 mb-1">Missing Imputation</label>
                  <select value={etlImputeStrategy} onChange={(e) => setEtlImputeStrategy(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                    <option value="median">Median</option>
                    <option value="mean">Mean</option>
                    <option value="mode">Mode</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-600 mb-1">Outlier Method</label>
                  <select value={etlOutlierMethod} onChange={(e) => setEtlOutlierMethod(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                    <option value="iqr_clip">IQR Clipping (1.5×)</option>
                    <option value="zscore_clip">Z-Score Clipping</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-600 mb-1">Feature Scaling</label>
                  <select value={etlScaleType} onChange={(e) => setEtlScaleType(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                    <option value="standard">StandardScaler</option>
                    <option value="minmax">MinMaxScaler</option>
                    <option value="robust">RobustScaler</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end pt-1">
                <div>
                  <label className="block font-medium text-slate-600 mb-1">Convert Column Type (Optional)</label>
                  <select value={etlConvertCol} onChange={(e) => setEtlConvertCol(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                    <option value="">None</option>
                    {(etlPreview?.columns || []).map((c: string) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-600 mb-1">Target Data Type</label>
                  <select value={etlConvertType} onChange={(e) => setEtlConvertType(e.target.value)} disabled={!etlConvertCol} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white disabled:opacity-50">
                    <option value="numeric">Numeric / Float</option>
                    <option value="integer">Integer</option>
                    <option value="string">String / Text</option>
                  </select>
                </div>
                <label className="flex items-center gap-2 py-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={etlStandardizeNames}
                    onChange={(e) => setEtlStandardizeNames(e.target.checked)}
                    className="w-4 h-4 accent-blue-700 rounded"
                  />
                  <span className="font-medium text-slate-700">Standardize State/District Names</span>
                </label>
              </div>

              {etlResult && (
                <div className="space-y-3 border-t border-slate-200 pt-3">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-emerald-50/60 p-3 rounded border border-emerald-200">
                    <div><span className="text-slate-500 block text-[10px]">Rows Before / After</span><b className="text-navy-900">{etlResult.rows_before} → {etlResult.rows_after}</b></div>
                    <div><span className="text-slate-500 block text-[10px]">Nulls Imputed</span><b className="text-navy-900">{etlResult.missing_imputed_count}</b></div>
                    <div><span className="text-slate-500 block text-[10px]">Outliers Handled</span><b className="text-navy-900">{etlResult.outliers_handled_count}</b></div>
                    <div><span className="text-slate-500 block text-[10px]">Runtime</span><b className="text-navy-900">{etlResult.execution_time_ms} ms</b></div>
                  </div>
                  {etlResult.profile_before && etlResult.profile_after && (
                    <div className="bg-white border border-slate-200 rounded overflow-hidden">
                      <table className="w-full text-left text-[11px]">
                        <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                          <tr>
                            <th className="py-1.5 px-3 font-semibold">Quality Check</th>
                            <th className="py-1.5 px-3 text-right font-semibold">Before ETL</th>
                            <th className="py-1.5 px-3 text-right font-semibold">After ETL</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 text-slate-700 font-mono">
                          <tr>
                            <td className="py-1.5 px-3 font-sans">Row Count</td>
                            <td className="py-1.5 px-3 text-right">{etlResult.profile_before.total_rows}</td>
                            <td className="py-1.5 px-3 text-right font-semibold text-navy-900">{etlResult.profile_after.total_rows}</td>
                          </tr>
                          <tr>
                            <td className="py-1.5 px-3 font-sans">Missing Cells</td>
                            <td className="py-1.5 px-3 text-right">{etlResult.profile_before.total_nulls}</td>
                            <td className="py-1.5 px-3 text-right font-semibold text-teal-700">{etlResult.profile_after.total_nulls}</td>
                          </tr>
                          <tr>
                            <td className="py-1.5 px-3 font-sans">Duplicate Rows</td>
                            <td className="py-1.5 px-3 text-right">{etlResult.profile_before.duplicate_rows}</td>
                            <td className="py-1.5 px-3 text-right font-semibold text-teal-700">{etlResult.profile_after.duplicate_rows}</td>
                          </tr>
                          <tr>
                            <td className="py-1.5 px-3 font-sans">Invalid Values</td>
                            <td className="py-1.5 px-3 text-right">{etlResult.profile_before.invalid_values}</td>
                            <td className="py-1.5 px-3 text-right font-semibold text-teal-700">{etlResult.profile_after.invalid_values}</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  )}
                  <div className="bg-slate-50 border border-slate-200 rounded p-3 space-y-1 max-h-40 overflow-y-auto">
                    <div className="font-semibold text-navy-900 mb-1">Operations Applied</div>
                    {(etlResult.transformations_log || []).map((log: string, idx: number) => (
                      <div key={idx} className="text-[11px] text-slate-600">• {log}</div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="px-5 py-3 border-t border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2">
              {etlResult?.cleaned_file_path ? (
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => api.downloadFile(api.getCleanedEtlUrl(etlResult.dataset_name), `cleaned_${etlResult.dataset_name}.csv`)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold text-teal-800 bg-teal-50 border border-teal-200 hover:bg-teal-100 cursor-pointer"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>Download Cleaned CSV</span>
                  </button>
                  {etlResult.cleaned_dataset_id && (
                    <Link
                      to={`/explore?tab=custom:${etlResult.cleaned_dataset_id}`}
                      onClick={() => setEtlDataset(null)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold text-blue-700 bg-blue-50 border border-blue-200 hover:bg-blue-100"
                    >
                      <span>Open in Explore Data</span>
                      <ExternalLink className="w-3 h-3" />
                    </Link>
                  )}
                </div>
              ) : (
                <span />
              )}
              <div className="flex items-center gap-2">
                <button onClick={() => setEtlDataset(null)} className="px-3 py-1.5 rounded text-xs font-medium text-slate-600 hover:bg-slate-200/60 cursor-pointer">
                  Close
                </button>
                <button
                  onClick={handleRunEtl}
                  disabled={etlRunning || !etlPreview}
                  className="px-4 py-1.5 rounded text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
                >
                  {etlRunning ? 'Processing...' : 'Run ETL Pipeline'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-sm w-full p-5 shadow-lg space-y-3">
            <h3 className="text-sm font-bold text-navy-900">Confirm Dataset Deletion</h3>
            <p className="text-xs text-slate-600">
              Remove <b>{deleteTarget.title}</b> (v{deleteTarget.version}) from the dataset registry?
            </p>
            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setDeleteTarget(null)}
                className="px-3 py-1.5 rounded text-xs font-medium text-slate-600 hover:bg-slate-100 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmDelete}
                className="px-3.5 py-1.5 rounded text-xs font-semibold text-white bg-red-600 hover:bg-red-700 cursor-pointer"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Combine / Merge Datasets Modal */}
      {showCombineModal && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-lg w-full p-5 shadow-lg space-y-4 text-xs">
            <div className="flex items-center justify-between pb-2.5 border-b border-slate-100">
              <div>
                <h3 className="text-sm font-bold text-navy-900">Combine / Merge Datasets (ETL)</h3>
                <p className="text-[11px] text-slate-500">Join two registered CSV/Excel datasets cleanly without modifying originals.</p>
              </div>
              <button onClick={() => setShowCombineModal(false)} className="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            {error && <div className="p-2.5 rounded bg-red-50 border border-red-200 text-red-700">{error}</div>}

            <form onSubmit={handleCombineDatasets} className="space-y-3">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Primary Dataset (Left)</label>
                <select value={combineLeftId} onChange={(e) => setCombineLeftId(Number(e.target.value))} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                  {tabularDatasets.map((d) => (
                    <option key={d.id} value={d.id}>{d.title} ({d.row_count} rows)</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Secondary Dataset (Right)</label>
                <select value={combineRightId} onChange={(e) => setCombineRightId(Number(e.target.value))} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                  {tabularDatasets.map((d) => (
                    <option key={d.id} value={d.id}>{d.title} ({d.row_count} rows)</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Join Key Column</label>
                  <input type="text" value={combineJoinKey} onChange={(e) => setCombineJoinKey(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5" required />
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Join Type</label>
                  <select value={combineHow} onChange={(e) => setCombineHow(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white">
                    <option value="inner">Inner Join (Matched Only)</option>
                    <option value="left">Left Join (Keep All Left)</option>
                    <option value="outer">Outer Join (Union Keys)</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Merged Output Title</label>
                <input type="text" value={combineOutputName} onChange={(e) => setCombineOutputName(e.target.value)} className="w-full border border-slate-300 rounded px-2.5 py-1.5" required />
              </div>

              {combineResult && (
                <div className="p-2.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 space-y-1">
                  <div><b>Merged:</b> {combineResult.title} ({combineResult.rows_after} rows × {combineResult.column_count} cols)</div>
                  <Link
                    to={`/explore?tab=custom:${combineResult.combined_dataset_id}`}
                    onClick={() => setShowCombineModal(false)}
                    className="inline-flex items-center gap-1 font-semibold text-blue-700 hover:underline"
                  >
                    <span>Explore Merged Dataset</span>
                    <ExternalLink className="w-3 h-3" />
                  </Link>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button type="button" onClick={() => setShowCombineModal(false)} className="px-3 py-1.5 rounded text-slate-600 hover:bg-slate-100 cursor-pointer">
                  Close
                </button>
                <button type="submit" disabled={combining} className="px-4 py-1.5 rounded font-semibold text-white bg-navy-900 hover:bg-navy-800 disabled:opacity-50 cursor-pointer">
                  {combining ? 'Merging...' : 'Merge Datasets'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

