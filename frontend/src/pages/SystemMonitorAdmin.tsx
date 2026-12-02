import React, { useState, useEffect } from 'react';
import { api } from '@/services/api';
import { Save, CheckCircle2, HardDriveDownload, RotateCcw, Plus } from 'lucide-react';
import { AuditLogs } from './AuditLogs';

export const SystemMonitorAdmin: React.FC = () => {
  const [sysInfo, setSysInfo] = useState<any>(null);
  const [settings, setSettings] = useState<any[]>([]);
  const [formValues, setFormValues] = useState<Record<string, string>>({});
  const [backups, setBackups] = useState<any[]>([]);
  const [backingUp, setBackingUp] = useState<boolean>(false);
  const [restoringFile, setRestoringFile] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [saving, setSaving] = useState<boolean>(false);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadMonitoringData = () => {
    Promise.all([api.getSystemInfo(), api.getSystemSettings(), api.getBackups().catch(() => [])])
      .then(([info, setRows, bkpRows]) => {
        setSysInfo(info);
        setSettings(setRows || []);
        setBackups(bkpRows || []);
        const init: Record<string, string> = {};
        (setRows || []).forEach((r: any) => {
          init[r.setting_key] = r.setting_value;
        });
        setFormValues(init);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load system monitoring details.');
        setLoading(false);
      });
  };

  useEffect(() => {
    loadMonitoringData();
  }, []);

  const handleCreateBackup = async () => {
    setBackingUp(true);
    setError(null);
    setSavedNotice(null);
    try {
      const res = await api.createBackup();
      setSavedNotice(`Database backup created: ${res.filename} (${res.size_mb} MB)`);
      loadMonitoringData();
    } catch (err: any) {
      setError(err.message || 'Backup creation failed.');
    } finally {
      setBackingUp(false);
    }
  };

  const handleRestoreBackup = async (filename: string) => {
    if (!window.confirm(`Restore database from '${filename}'? A safety backup of the current database will be saved first.`)) {
      return;
    }
    setRestoringFile(filename);
    setError(null);
    setSavedNotice(null);
    try {
      const res = await api.restoreBackup(filename);
      setSavedNotice(res.message || `Restored database from ${filename}.`);
      loadMonitoringData();
    } catch (err: any) {
      setError(err.message || 'Restore failed.');
    } finally {
      setRestoringFile(null);
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedNotice(null);
    try {
      await api.updateSystemSettings(formValues);
      setSavedNotice('Platform settings saved.');
    } catch (err: any) {
      setError(err.message || 'Failed to save settings.');
    } finally {
      setSaving(false);
    }
  };

  const counts = sysInfo?.counts || {};
  const runtime = sysInfo?.runtime || {};
  const recentJobs = sysInfo?.recent_jobs || [];

  return (
    <div className="space-y-5">
      {error && <div className="p-2.5 bg-red-50 border border-red-200 rounded text-xs text-red-700">{error}</div>}
      {savedNotice && (
        <div className="p-2.5 bg-emerald-50 border border-emerald-200 rounded text-xs text-emerald-800 flex items-center gap-1.5">
          <CheckCircle2 className="w-3.5 h-3.5" />
          <span>{savedNotice}</span>
        </div>
      )}

      {/* System Summary Strip */}
      <div className="bg-white rounded-lg border border-slate-200 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 divide-y sm:divide-y-0 sm:divide-x divide-slate-100">
        {[
          { label: 'Active Users', val: loading ? '—' : `${counts.active_users ?? 0}/${counts.total_users ?? 0}` },
          { label: 'Active Datasets', val: loading ? '—' : `${counts.active_datasets ?? 0}/${counts.total_datasets ?? 0}` },
          { label: 'UDISE+ 25–26 Districts', val: loading ? '—' : counts.udise_2025_26_districts ?? 0 },
          { label: 'Trained ML Models', val: loading ? '—' : counts.trained_ml_models ?? 0 },
          { label: 'ETL / Import Jobs', val: loading ? '—' : counts.total_etl_jobs ?? 0 },
          { label: 'SQLite Size', val: loading ? '—' : `${runtime.database_size_mb ?? 0} MB` },
        ].map((item) => (
          <div key={item.label} className="p-3.5">
            <div className="text-[11px] text-slate-500">{item.label}</div>
            <div className="text-base font-bold text-navy-900 mt-0.5">{item.val}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Platform Settings */}
        <form onSubmit={handleSaveSettings} className="lg:col-span-5 bg-white rounded-lg border border-slate-200 p-4 space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <span className="text-xs font-semibold text-navy-900">Platform Settings</span>
            <span className="text-[11px] text-slate-400">
              Python {runtime.python_version || '—'} · FastAPI {runtime.fastapi_version || '—'}
            </span>
          </div>

          <div className="space-y-3 text-xs">
            {settings.map((s) => (
              <div key={s.setting_key}>
                <label className="block font-medium text-slate-700 mb-1">{s.label}</label>
                {s.setting_key === 'default_dataset_vintage' ? (
                  <select
                    value={formValues[s.setting_key] || ''}
                    onChange={(e) => setFormValues({ ...formValues, [s.setting_key]: e.target.value })}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white"
                  >
                    <option value="udise_2025_26">UDISE+ 2025–26</option>
                    <option value="historical_2015_16">Baseline 2011 / 2015–16</option>
                  </select>
                ) : s.setting_key === 'allow_analyst_exports' ? (
                  <select
                    value={formValues[s.setting_key] || 'true'}
                    onChange={(e) => setFormValues({ ...formValues, [s.setting_key]: e.target.value })}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5 bg-white"
                  >
                    <option value="true">Enabled</option>
                    <option value="false">Disabled</option>
                  </select>
                ) : (
                  <input
                    type="text"
                    value={formValues[s.setting_key] || ''}
                    onChange={(e) => setFormValues({ ...formValues, [s.setting_key]: e.target.value })}
                    className="w-full border border-slate-300 rounded px-2.5 py-1.5"
                  />
                )}
              </div>
            ))}
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full py-2 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 inline-flex items-center justify-center gap-1.5 cursor-pointer"
          >
            <Save className="w-3.5 h-3.5" />
            <span>{saving ? 'Saving...' : 'Save Settings'}</span>
          </button>
        </form>

        {/* Dataset Processing Jobs */}
        <div className="lg:col-span-7 bg-white rounded-lg border border-slate-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-100 text-xs font-semibold text-navy-900">
            Dataset Processing Status
          </div>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                <tr>
                  <th className="py-2 px-3">Dataset</th>
                  <th className="py-2 px-3">Step</th>
                  <th className="py-2 px-3 text-right">Rows</th>
                  <th className="py-2 px-3 text-center">Status</th>
                  <th className="py-2 px-3">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {recentJobs.length === 0 ? (
                  <tr><td colSpan={5} className="py-8 text-center text-slate-400">No dataset processing jobs recorded yet.</td></tr>
                ) : (
                  recentJobs.map((j: any) => (
                    <tr key={j.id}>
                      <td className="py-2 px-3 font-medium text-navy-900">{j.dataset_name}</td>
                      <td className="py-2 px-3 text-slate-600">{j.step_name}</td>
                      <td className="py-2 px-3 text-right font-mono">{j.rows_after}</td>
                      <td className="py-2 px-3 text-center">
                        <span className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 text-[10px] font-semibold">
                          {j.status}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-slate-500 font-mono text-[11px]">{j.created_at}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Database Backup & Recovery (SQLite Atomic Snapshots) */}
      <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-100">
          <div>
            <h3 className="text-xs font-semibold text-navy-900">Database Backup &amp; Recovery</h3>
            <p className="text-[11px] text-slate-500">Create atomic SQLite database snapshots and safely restore verified snapshots.</p>
          </div>
          <button
            type="button"
            onClick={handleCreateBackup}
            disabled={backingUp}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 disabled:opacity-50 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>{backingUp ? 'Creating Snapshot...' : 'Create Backup Snapshot'}</span>
          </button>
        </div>

        {backups.length === 0 ? (
          <div className="text-xs text-slate-400 py-4 text-center">No snapshots created yet. Click "Create Backup Snapshot" above.</div>
        ) : (
          <div className="overflow-x-auto max-h-52">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                <tr>
                  <th className="py-2 px-3">Snapshot Filename</th>
                  <th className="py-2 px-3 text-right">Size</th>
                  <th className="py-2 px-3">Created At</th>
                  <th className="py-2 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {backups.map((b) => (
                  <tr key={b.filename} className="hover:bg-slate-50">
                    <td className="py-2 px-3 font-mono font-medium text-navy-900">{b.filename}</td>
                    <td className="py-2 px-3 text-right font-mono">{b.size_mb} MB</td>
                    <td className="py-2 px-3 text-slate-500 font-mono text-[11px]">{b.created_at}</td>
                    <td className="py-2 px-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => api.downloadFile(api.getBackupDownloadUrl(b.filename), b.filename)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border border-slate-200 hover:bg-slate-100 text-[11px] font-medium text-slate-700 cursor-pointer"
                        >
                          <HardDriveDownload className="w-3 h-3" />
                          <span>Download</span>
                        </button>
                        <button
                          type="button"
                          disabled={restoringFile === b.filename}
                          onClick={() => handleRestoreBackup(b.filename)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border border-amber-200 bg-amber-50 hover:bg-amber-100 text-[11px] font-semibold text-amber-800 disabled:opacity-50 cursor-pointer"
                        >
                          <RotateCcw className="w-3 h-3" />
                          <span>{restoringFile === b.filename ? 'Restoring...' : 'Restore'}</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Administrative Activity Audit Logs */}
      <div>
        <AuditLogs />
      </div>
    </div>
  );
};

