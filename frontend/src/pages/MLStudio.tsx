import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { Play, AlertCircle, AlertTriangle, ChevronDown, ChevronUp, Download } from 'lucide-react';
import { ChartCard } from '@/components/ui/ChartCard';
import { getFeatureLabel } from '@/utils/featureLabels';

interface MLStudioProps {
  mode?: 'classification' | 'regression';
  defaultDataset?: 'udise_2025_26' | 'historical_2015_16';
}

const FEATURE_DEFAULTS: Record<string, { label: string; defaultVal: number; min: number; max: number; step: number }> = {
  overall_literacy: { label: 'Overall Literacy (%)', defaultVal: 73.4, min: 20, max: 100, step: 0.5 },
  female_literacy: { label: 'Female Literacy (%)', defaultVal: 64.6, min: 15, max: 100, step: 0.5 },
  urban_pop_pct: { label: 'Urban Population (%)', defaultVal: 26.5, min: 0, max: 100, step: 0.5 },
  schools_with_electricity_pct: { label: 'School Electricity (%)', defaultVal: 79.1, min: 0, max: 100, step: 0.5 },
  schools_with_water_pct: { label: 'Drinking Water (%)', defaultVal: 99.0, min: 0, max: 100, step: 0.5 },
  schools_with_computer_pct: { label: 'School Computers (%)', defaultVal: 52.7, min: 0, max: 100, step: 0.5 },
  pupil_teacher_ratio: { label: 'PTR Proxy Index', defaultVal: 12.0, min: 1, max: 100, step: 0.5 },
  overall_ptr: { label: 'Overall PTR', defaultVal: 24.0, min: 5, max: 80, step: 0.5 },
  govt_enrolment_pct: { label: 'Govt Enrolment (%)', defaultVal: 55.0, min: 5, max: 100, step: 0.5 },
  pvt_enrolment_pct: { label: 'Private Enrolment (%)', defaultVal: 35.0, min: 0, max: 90, step: 0.5 },
  sc_enrolment_pct: { label: 'SC Enrolment (%)', defaultVal: 17.0, min: 0, max: 60, step: 0.5 },
  st_enrolment_pct: { label: 'ST Enrolment (%)', defaultVal: 9.0, min: 0, max: 95, step: 0.5 },
  dropout_secondary_pct: { label: 'Secondary Dropout (%)', defaultVal: 8.5, min: 0, max: 40, step: 0.5 },
  transition_middle_to_sec_pct: { label: 'Mid-to-Sec Transition (%)', defaultVal: 88.0, min: 30, max: 100, step: 0.5 },
  library_pct: { label: 'Schools with Library (%)', defaultVal: 85.0, min: 10, max: 100, step: 0.5 },
  playground_pct: { label: 'Schools with Playground (%)', defaultVal: 75.0, min: 10, max: 100, step: 0.5 },
  electricity_pct: { label: 'Electricity (25–26 %)', defaultVal: 95.0, min: 10, max: 100, step: 0.5 },
  drinking_water_pct: { label: 'Drinking Water (25–26 %)', defaultVal: 99.0, min: 10, max: 100, step: 0.5 },
  girls_toilet_pct: { label: 'Girls Toilets (25–26 %)', defaultVal: 97.5, min: 10, max: 100, step: 0.5 },
  computer_pct: { label: 'Computers (25–26 %)', defaultVal: 70.0, min: 5, max: 100, step: 0.5 },
  internet_pct: { label: 'Internet (25–26 %)', defaultVal: 67.0, min: 5, max: 100, step: 0.5 },
  smart_classroom_func_pct: { label: 'Smart Classrooms (25–26 %)', defaultVal: 37.0, min: 0, max: 100, step: 0.5 },
};

const HISTORICAL_FEATURES = [
  'overall_literacy',
  'female_literacy',
  'urban_pop_pct',
  'schools_with_electricity_pct',
  'schools_with_water_pct',
  'schools_with_computer_pct',
  'pupil_teacher_ratio',
];

const MODERN_DIGITAL_PRIORITY_FEATURES = [
  'overall_ptr',
  'govt_enrolment_pct',
  'pvt_enrolment_pct',
  'sc_enrolment_pct',
  'st_enrolment_pct',
  'dropout_secondary_pct',
  'transition_middle_to_sec_pct',
  'library_pct',
  'playground_pct',
];

const MODERN_FULL_FEATURES = [
  'electricity_pct',
  'drinking_water_pct',
  'girls_toilet_pct',
  'computer_pct',
  'internet_pct',
  'overall_ptr',
  'transition_middle_to_sec_pct',
  'govt_enrolment_pct',
  'pvt_enrolment_pct',
  'library_pct',
  'playground_pct',
  'smart_classroom_func_pct',
];

function getDefaultFeaturesForTask(task: any): string[] {
  if (!task) return [];
  if (Array.isArray(task.default_features) && task.default_features.length > 0) {
    return task.default_features;
  }
  if ((task.dataset || 'historical_2015_16') === 'udise_2025_26') {
    if (task.target_variable === 'is_digital_priority') return MODERN_DIGITAL_PRIORITY_FEATURES;
    return MODERN_FULL_FEATURES.filter((f) => f !== task.target_variable);
  }
  return HISTORICAL_FEATURES.filter((f) => f !== task.target_variable);
}

export const MLStudio: React.FC<MLStudioProps> = ({ mode = 'classification', defaultDataset = 'udise_2025_26' }) => {
  const [allTasks, setAllTasks] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [selectedTask, setSelectedTask] = useState<any>(null);
  const [selectedFeatures, setSelectedFeatures] = useState<string[]>([]);
  const [algorithm, setAlgorithm] = useState<string>('RandomForest');
  const [testSize, setTestSize] = useState<number>(0.2);
  const [nEstimators, setNEstimators] = useState<number>(200);
  const [maxDepth, setMaxDepth] = useState<number>(10);
  const [minSamplesLeaf, setMinSamplesLeaf] = useState<number>(3);
  const [learningRate, setLearningRate] = useState<number>(0.05);
  const [cParam, setCParam] = useState<number>(1.0);
  const [alphaParam, setAlphaParam] = useState<number>(1.0);
  const [nNeighbors, setNNeighbors] = useState<number>(5);
  const [training, setTraining] = useState<boolean>(false);
  const [trainError, setTrainError] = useState<string | null>(null);

  const [activeModel, setActiveModel] = useState<any>(null);
  const [savedModels, setSavedModels] = useState<any[]>([]);
  const [showPredictPanel, setShowPredictPanel] = useState<boolean>(false);
  const [inferenceInputs, setInferenceInputs] = useState<Record<string, number>>(() => {
    const init: Record<string, number> = {};
    Object.entries(FEATURE_DEFAULTS).forEach(([k, v]) => {
      init[k] = v.defaultVal;
    });
    return init;
  });
  const [predictionOutput, setPredictionOutput] = useState<any>(null);
  const [predicting, setPredicting] = useState<boolean>(false);
  const [predictError, setPredictError] = useState<string | null>(null);

  useEffect(() => {
    api.getMLTasks().then((taskList) => {
      setAllTasks(taskList || []);
    });
    loadSavedModels(true);
  }, [mode]);

  useEffect(() => {
    const filtered = (allTasks || []).filter(
      (t: any) => t.task_type === mode && (t.dataset || 'historical_2015_16') === defaultDataset
    );
    setTasks(filtered);
    if (filtered.length > 0) {
      setSelectedTask(filtered[0]);
      setAlgorithm(filtered[0].algorithms[0]);
      setSelectedFeatures(getDefaultFeaturesForTask(filtered[0]));
    } else {
      setSelectedTask(null);
      setSelectedFeatures([]);
    }
  }, [allTasks, mode, defaultDataset]);

  const loadSavedModels = (selectMatching = false) => {
    api.getMLModels().then((models) => {
      const filtered = (models || []).filter((m: any) => m.task_type === mode);
      setSavedModels(filtered);
      if (selectMatching) {
        const preferred =
          filtered.find((m: any) =>
            defaultDataset === 'udise_2025_26'
              ? ['dropout_secondary_pct', 'is_digital_priority', 'pgi_score'].includes(m.target_variable)
              : ['is_high_need', 'overall_literacy', 'composite_educational_index'].includes(m.target_variable)
          ) || filtered[0];
        setActiveModel(preferred || null);
      }
    });
  };

  useEffect(() => {
    if (savedModels.length === 0) return;
    const match = savedModels.find((m: any) => (m.dataset || 'historical_2015_16') === defaultDataset);
    if (match && (!activeModel || (activeModel.dataset && activeModel.dataset !== defaultDataset))) {
      setActiveModel(match);
    }
  }, [defaultDataset, savedModels]);

  const handleExportModelMetrics = () => {
    if (!activeModel) return;
    const blob = new Blob([JSON.stringify(activeModel, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${activeModel.model_name}_evaluation.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleTaskChange = (taskName: string) => {
    const t = tasks.find((item) => item.name === taskName);
    if (t) {
      setSelectedTask(t);
      setAlgorithm(t.algorithms[0]);
      setSelectedFeatures(getDefaultFeaturesForTask(t));
    }
  };

  const toggleFeature = (feat: string) => {
    setSelectedFeatures((prev) =>
      prev.includes(feat) ? (prev.length > 1 ? prev.filter((f) => f !== feat) : prev) : [...prev, feat]
    );
  };

  const candidateFeatures = getDefaultFeaturesForTask(selectedTask);

  const handleTrain = async () => {
    if (!selectedTask || selectedFeatures.length === 0) return;
    setTraining(true);
    setTrainError(null);
    setPredictionOutput(null);

    const hyperparameters: Record<string, number> = {};
    if (algorithm === 'RandomForest') {
      hyperparameters.n_estimators = nEstimators;
      hyperparameters.max_depth = maxDepth;
      hyperparameters.min_samples_leaf = minSamplesLeaf;
    } else if (algorithm === 'GradientBoosting') {
      hyperparameters.n_estimators = nEstimators;
      hyperparameters.max_depth = Math.min(maxDepth, 6);
      hyperparameters.learning_rate = learningRate;
    } else if (algorithm === 'DecisionTree') {
      hyperparameters.max_depth = maxDepth;
      hyperparameters.min_samples_leaf = minSamplesLeaf;
    } else if (algorithm === 'LogisticRegression') {
      hyperparameters.C = cParam;
    } else if (algorithm === 'Ridge') {
      hyperparameters.alpha = alphaParam;
    } else if (algorithm === 'KNN') {
      hyperparameters.n_neighbors = nNeighbors;
    }

    try {
      const res = await api.trainMLModel({
        task_type: selectedTask.task_type,
        algorithm,
        target_variable: selectedTask.target_variable,
        feature_variables: selectedFeatures,
        dataset: selectedTask.dataset || defaultDataset,
        test_size: testSize,
        random_state: 42,
        hyperparameters,
      });
      setActiveModel({
        ...res,
        features_used:
          Object.keys(res.feature_importances || {}).length > 0
            ? Object.keys(res.feature_importances)
            : selectedFeatures,
      });
      loadSavedModels(false);
    } catch (err: any) {
      setTrainError(err.message || 'Model training failed.');
    } finally {
      setTraining(false);
    }
  };

  const modelFeatures: string[] =
    activeModel?.features_used || Object.keys(activeModel?.feature_importances || {}) || [];

  const handlePredict = async () => {
    if (!activeModel) return;
    setPredicting(true);
    setPredictError(null);

    const payload: Record<string, number> = {};
    modelFeatures.forEach((f) => {
      payload[f] = inferenceInputs[f] ?? FEATURE_DEFAULTS[f]?.defaultVal ?? 0;
    });

    try {
      const res = await api.predictML(activeModel.model_name, payload, defaultDataset);
      setPredictionOutput(res);
    } catch (err: any) {
      setPredictError(err.message || 'Prediction failed.');
    } finally {
      setPredicting(false);
    }
  };

  const importanceEntries = activeModel?.feature_importances
    ? Object.entries(activeModel.feature_importances as Record<string, number>).sort(
        (a, b) => Math.abs(b[1]) - Math.abs(a[1])
      )
    : [];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Left: Clean Model Configuration */}
      <div className="lg:col-span-4 space-y-4">
        <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-4">
          <div className="text-[13px] font-semibold text-navy-900 pb-2 border-b border-slate-100">
            Configure {mode === 'classification' ? 'Classifier' : 'Regressor'}
          </div>

          {trainError && (
            <div className="p-2.5 rounded bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span>{trainError}</span>
            </div>
          )}

          <div className="space-y-3.5 text-xs">
            <div>
              <label className="block font-medium text-slate-600 mb-1">3. Target Variable</label>
              <select
                value={selectedTask?.name || ''}
                onChange={(e) => handleTaskChange(e.target.value)}
                className="w-full border border-slate-200 rounded-md p-2 bg-white text-xs font-medium text-navy-900"
              >
                {tasks.map((t) => (
                  <option key={t.name} value={t.name}>
                    {t.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-medium text-slate-600 mb-1.5">
                Input Features ({selectedFeatures.length}/{candidateFeatures.length})
              </label>
              <div className="flex flex-wrap gap-1.5">
                {candidateFeatures.map((f) => {
                  const active = selectedFeatures.includes(f);
                  return (
                    <button
                      key={f}
                      type="button"
                      onClick={() => toggleFeature(f)}
                      className={`px-2 py-1 rounded text-[11px] font-medium border transition-colors cursor-pointer ${
                        active
                          ? 'bg-navy-900 text-white border-navy-900'
                          : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                      }`}
                    >
                      {getFeatureLabel(f, true)}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="pt-1 border-t border-slate-100 space-y-3">
              <div className="text-[11px] font-medium text-slate-600">4. Model Parameters</div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] text-slate-500 mb-1">Algorithm</label>
                  <select
                    value={algorithm}
                    onChange={(e) => setAlgorithm(e.target.value)}
                    className="w-full border border-slate-200 rounded-md p-2 bg-white text-xs font-medium"
                  >
                    {selectedTask?.algorithms.map((algo: string) => (
                      <option key={algo} value={algo}>
                        {algo}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] text-slate-500 mb-1">Test Split</label>
                  <select
                    value={testSize}
                    onChange={(e) => setTestSize(Number(e.target.value))}
                    className="w-full border border-slate-200 rounded-md p-2 bg-white text-xs font-medium"
                  >
                    <option value={0.2}>20% Test</option>
                    <option value={0.25}>25% Test</option>
                    <option value={0.3}>30% Test</option>
                  </select>
                </div>
              </div>

              {(algorithm === 'RandomForest' || algorithm === 'GradientBoosting') && (
                <div className="space-y-2.5">
                  <div>
                    <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                      <span>Trees (n_estimators)</span>
                      <span className="font-mono font-semibold text-navy-900">{nEstimators}</span>
                    </div>
                    <input
                      type="range"
                      min={50}
                      max={300}
                      step={25}
                      value={nEstimators}
                      onChange={(e) => setNEstimators(Number(e.target.value))}
                      className="w-full accent-blue-600 cursor-pointer"
                    />
                  </div>
                  <div>
                    <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                      <span>Max Depth (Regularization)</span>
                      <span className="font-mono font-semibold text-navy-900">{algorithm === 'GradientBoosting' ? Math.min(maxDepth, 6) : maxDepth}</span>
                    </div>
                    <input
                      type="range"
                      min={3}
                      max={algorithm === 'GradientBoosting' ? 6 : 16}
                      step={1}
                      value={algorithm === 'GradientBoosting' ? Math.min(maxDepth, 6) : maxDepth}
                      onChange={(e) => setMaxDepth(Number(e.target.value))}
                      className="w-full accent-blue-600 cursor-pointer"
                    />
                  </div>
                  {algorithm === 'RandomForest' ? (
                    <div>
                      <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                        <span>Min Samples / Leaf</span>
                        <span className="font-mono font-semibold text-navy-900">{minSamplesLeaf}</span>
                      </div>
                      <input
                        type="range"
                        min={1}
                        max={10}
                        step={1}
                        value={minSamplesLeaf}
                        onChange={(e) => setMinSamplesLeaf(Number(e.target.value))}
                        className="w-full accent-blue-600 cursor-pointer"
                      />
                    </div>
                  ) : (
                    <div>
                      <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                        <span>Learning Rate</span>
                        <span className="font-mono font-semibold text-navy-900">{learningRate}</span>
                      </div>
                      <input
                        type="range"
                        min={0.01}
                        max={0.2}
                        step={0.01}
                        value={learningRate}
                        onChange={(e) => setLearningRate(Number(e.target.value))}
                        className="w-full accent-blue-600 cursor-pointer"
                      />
                    </div>
                  )}
                </div>
              )}

              {algorithm === 'DecisionTree' && (
                <div>
                  <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                    <span>Max Depth</span>
                    <span className="font-mono font-semibold text-navy-900">{maxDepth}</span>
                  </div>
                  <input
                    type="range"
                    min={2}
                    max={15}
                    step={1}
                    value={maxDepth}
                    onChange={(e) => setMaxDepth(Number(e.target.value))}
                    className="w-full accent-blue-600 cursor-pointer"
                  />
                </div>
              )}

              {algorithm === 'LogisticRegression' && (
                <div>
                  <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                    <span>Regularization (C)</span>
                    <span className="font-mono font-semibold text-navy-900">{cParam}</span>
                  </div>
                  <input
                    type="range"
                    min={0.1}
                    max={10}
                    step={0.1}
                    value={cParam}
                    onChange={(e) => setCParam(Number(e.target.value))}
                    className="w-full accent-blue-600 cursor-pointer"
                  />
                </div>
              )}

              {algorithm === 'Ridge' && (
                <div>
                  <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                    <span>Regularization (alpha)</span>
                    <span className="font-mono font-semibold text-navy-900">{alphaParam}</span>
                  </div>
                  <input
                    type="range"
                    min={0.1}
                    max={10}
                    step={0.1}
                    value={alphaParam}
                    onChange={(e) => setAlphaParam(Number(e.target.value))}
                    className="w-full accent-blue-600 cursor-pointer"
                  />
                </div>
              )}

              {algorithm === 'KNN' && (
                <div>
                  <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                    <span>Neighbors (k)</span>
                    <span className="font-mono font-semibold text-navy-900">{nNeighbors}</span>
                  </div>
                  <input
                    type="range"
                    min={3}
                    max={15}
                    step={2}
                    value={nNeighbors}
                    onChange={(e) => setNNeighbors(Number(e.target.value))}
                    className="w-full accent-blue-600 cursor-pointer"
                  />
                </div>
              )}
            </div>

            <button
              onClick={handleTrain}
              disabled={training || !selectedTask}
              className="w-full py-2 px-4 rounded-md text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 transition-colors flex items-center justify-center gap-2 cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{training ? 'Running Model...' : '5. Run Model'}</span>
            </button>
          </div>
        </div>

        {savedModels.length > 0 && (
          <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-2.5">
            <div className="text-xs font-semibold text-navy-900 pb-1.5 border-b border-slate-100">
              Trained Runs ({savedModels.length})
            </div>
            <div className="space-y-1.5 max-h-52 overflow-y-auto">
              {savedModels.map((m) => (
                <button
                  key={m.model_name}
                  onClick={() => {
                    setActiveModel(m);
                    setPredictionOutput(null);
                    setPredictError(null);
                  }}
                  className={`w-full text-left px-2.5 py-2 rounded border text-xs transition-colors cursor-pointer ${
                    activeModel?.model_name === m.model_name
                      ? 'border-blue-600 bg-blue-50/40'
                      : 'border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between font-semibold text-navy-900">
                    <span>{m.algorithm}</span>
                    <span className="font-mono text-blue-700">
                      {m.task_type === 'classification'
                        ? `${(m.test_score * 100).toFixed(1)}% Acc`
                        : `R² ${Number(m.test_score).toFixed(3)}`}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-400 truncate">
                    {getFeatureLabel(m.target_variable, true)}
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Right: Clean Results */}
      <div className="lg:col-span-8 space-y-4">
        {activeModel ? (
          <>
            {/* Model Context Banner (Primary vs Proxy Task Notice + Train/Test Metadata + Export) */}
            <div className="bg-white rounded-lg border border-slate-200 px-4 py-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="space-y-0.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-navy-900">{activeModel.algorithm}</span>
                  <span className="text-slate-400">·</span>
                  <span className="text-slate-600">{getFeatureLabel(activeModel.target_variable, true)}</span>
                  {activeModel.target_variable === 'dropout_secondary_pct' && (
                    <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 text-[10px] font-semibold">
                      Primary Supervised Model
                    </span>
                  )}
                  {activeModel.is_proxy_task && (
                    <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 text-[10px] font-semibold">
                      Formula-Derived Proxy Target
                    </span>
                  )}
                </div>
                {activeModel.task_note && (
                  <p className="text-[11px] text-slate-500">{activeModel.task_note}</p>
                )}
                {activeModel.fit_diagnosis && (
                  <p className="text-[11px] text-slate-600 font-medium">{activeModel.fit_diagnosis}</p>
                )}
              </div>

              <div className="flex items-center gap-2">
                {activeModel.metrics?.n_train && (
                  <span className="text-[11px] font-mono text-slate-500 bg-slate-50 px-2 py-1 rounded border border-slate-200">
                    Train {activeModel.metrics.n_train} / Test {activeModel.metrics.n_test}
                  </span>
                )}
                <button
                  type="button"
                  onClick={handleExportModelMetrics}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 text-[11px] font-medium text-navy-900 cursor-pointer"
                >
                  <Download className="w-3 h-3 text-slate-500" />
                  <span>Export JSON</span>
                </button>
              </div>
            </div>

            {/* Compact Evaluation Strip */}
            <div
              className={`bg-white rounded-lg border border-slate-200 grid grid-cols-2 ${
                activeModel.task_type === 'classification' ? 'sm:grid-cols-6' : 'sm:grid-cols-5'
              } divide-y sm:divide-y-0 sm:divide-x divide-slate-100`}
            >
              {activeModel.task_type === 'classification' ? (
                <>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">Test Accuracy</span>
                    <span className="text-lg font-bold text-navy-900 font-mono">
                      {(activeModel.metrics.accuracy * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">Precision</span>
                    <span className="text-lg font-bold text-navy-900 font-mono">
                      {(activeModel.metrics.precision * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">Recall</span>
                    <span className="text-lg font-bold text-navy-900 font-mono">
                      {(activeModel.metrics.recall * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">F1 Score</span>
                    <span className="text-lg font-bold text-blue-700 font-mono">
                      {(activeModel.metrics.f1_score * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">ROC-AUC</span>
                    <span className="text-lg font-bold text-navy-900 font-mono">
                      {activeModel.metrics.roc_auc !== null && activeModel.metrics.roc_auc !== undefined
                        ? Number(activeModel.metrics.roc_auc).toFixed(3)
                        : '—'}
                    </span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">5-Fold CV Acc</span>
                    <span className="text-lg font-bold text-teal-700 font-mono">
                      {activeModel.metrics.cv_mean !== undefined ? `${(activeModel.metrics.cv_mean * 100).toFixed(1)}%` : '—'}
                    </span>
                  </div>
                </>
              ) : (
                <>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">Test R² (Variance Explained)</span>
                    <span className="text-lg font-bold text-navy-900 font-mono">{activeModel.metrics.r2_score}</span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">
                      MAE {String(activeModel.target_variable).includes('pct') ? '(pp)' : ''}
                    </span>
                    <span className="text-lg font-bold text-navy-900 font-mono">{activeModel.metrics.mae}</span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">MSE</span>
                    <span className="text-lg font-bold text-navy-900 font-mono">{activeModel.metrics.mse ?? '—'}</span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">
                      RMSE {String(activeModel.target_variable).includes('pct') ? '(pp)' : ''}
                    </span>
                    <span className="text-lg font-bold text-navy-900 font-mono">{activeModel.metrics.rmse}</span>
                  </div>
                  <div className="p-3.5">
                    <span className="text-[11px] text-slate-500 block">5-Fold CV R²</span>
                    <span className="text-lg font-bold text-blue-700 font-mono">{activeModel.metrics.cv_mean_r2}</span>
                  </div>
                </>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {importanceEntries.length > 0 && (
                <ChartCard
                  title="Feature Importance (Non-Causal)"
                  subtitle={`${activeModel.algorithm} · Predictive contribution only`}
                  heightClass="h-64"
                >
                  <Plot
                    data={[
                      {
                        type: 'bar',
                        orientation: 'h',
                        y: [...importanceEntries].reverse().map(([f]) => getFeatureLabel(f, true)),
                        x: [...importanceEntries].reverse().map(([, v]) => v),
                        marker: {
                          color: [...importanceEntries].reverse().map(([, v]) => (v >= 0 ? '#0F2942' : '#DC2626')),
                        },
                      },
                    ]}
                    layout={{
                      autosize: true,
                      height: 250,
                      margin: { l: 115, r: 16, t: 8, b: 32 },
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      xaxis: { gridcolor: '#F1F5F9', tickfont: { size: 9.5 } },
                      yaxis: { tickfont: { size: 9.5 } },
                    }}
                    useResizeHandler
                    style={{ width: '100%', height: '250px' }}
                    config={{ displayModeBar: false, responsive: true }}
                  />
                </ChartCard>
              )}

              {activeModel.confusion_matrix && (
                <ChartCard
                  title="Confusion Matrix (Test Set)"
                  subtitle="Predicted vs. actual classification"
                  heightClass="h-64"
                >
                  <Plot
                    data={[
                      {
                        z: activeModel.confusion_matrix,
                        x: ['Pred: Negative', 'Pred: Positive'],
                        y: ['Actual: Negative', 'Actual: Positive'],
                        type: 'heatmap',
                        colorscale: [
                          [0, '#EFF6FF'],
                          [1, '#0F2942'],
                        ],
                        showscale: false,
                      },
                    ]}
                    layout={{
                      autosize: true,
                      height: 250,
                      margin: { l: 105, r: 16, t: 12, b: 42 },
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      annotations: [0, 1].flatMap((r) =>
                        [0, 1].map((c) => ({
                          x: c === 0 ? 'Pred: Negative' : 'Pred: Positive',
                          y: r === 0 ? 'Actual: Negative' : 'Actual: Positive',
                          text: String(activeModel.confusion_matrix[r][c]),
                          font: { size: 14, color: r === c ? '#FFFFFF' : '#0F172A' },
                          showarrow: false,
                        }))
                      ),
                      yaxis: { autorange: 'reversed', tickfont: { size: 10 } },
                      xaxis: { tickfont: { size: 10 } },
                    }}
                    useResizeHandler
                    style={{ width: '100%', height: '250px' }}
                    config={{ displayModeBar: false, responsive: true }}
                  />
                </ChartCard>
              )}

              {activeModel.regression_plot?.samples && (
                <ChartCard
                  title="Actual vs. Predicted"
                  subtitle="Held-out test districts vs. 45° reference line"
                  heightClass="h-64"
                >
                  <Plot
                    data={[
                      {
                        x: activeModel.regression_plot.samples.map((s: any) => s.actual),
                        y: activeModel.regression_plot.samples.map((s: any) => s.predicted),
                        mode: 'markers',
                        type: 'scatter',
                        marker: { color: '#2563EB', size: 6, opacity: 0.78 },
                      },
                      {
                        x: [
                          Math.min(...activeModel.regression_plot.samples.map((s: any) => s.actual)),
                          Math.max(...activeModel.regression_plot.samples.map((s: any) => s.actual)),
                        ],
                        y: [
                          Math.min(...activeModel.regression_plot.samples.map((s: any) => s.actual)),
                          Math.max(...activeModel.regression_plot.samples.map((s: any) => s.actual)),
                        ],
                        mode: 'lines',
                        type: 'scatter',
                        line: { color: '#0F2942', dash: 'dash', width: 1.5 },
                      },
                    ]}
                    layout={{
                      autosize: true,
                      height: 250,
                      margin: { l: 48, r: 16, t: 10, b: 40 },
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      showlegend: false,
                      xaxis: { title: { text: 'Actual', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                      yaxis: { title: { text: 'Predicted', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                    }}
                    useResizeHandler
                    style={{ width: '100%', height: '250px' }}
                    config={{ displayModeBar: false, responsive: true }}
                  />
                </ChartCard>
              )}

              {activeModel.regression_plot?.samples && (
                <ChartCard
                  title="Residual Plot (Test Set)"
                  subtitle="Prediction residuals (Actual − Predicted) across fitted values"
                  heightClass="h-64"
                >
                  <Plot
                    data={[
                      {
                        x: activeModel.regression_plot.samples.map((s: any) => s.predicted),
                        y: activeModel.regression_plot.samples.map((s: any) => s.residual ?? (s.actual - s.predicted)),
                        mode: 'markers',
                        type: 'scatter',
                        marker: { color: '#0D9488', size: 6, opacity: 0.78 },
                        hovertemplate: 'Predicted: %{x}<br>Residual: %{y}<extra></extra>',
                      },
                      {
                        x: [
                          Math.min(...activeModel.regression_plot.samples.map((s: any) => s.predicted)),
                          Math.max(...activeModel.regression_plot.samples.map((s: any) => s.predicted)),
                        ],
                        y: [0, 0],
                        mode: 'lines',
                        type: 'scatter',
                        line: { color: '#0F2942', dash: 'dash', width: 1.5 },
                        hoverinfo: 'skip',
                      },
                    ]}
                    layout={{
                      autosize: true,
                      height: 250,
                      margin: { l: 48, r: 16, t: 10, b: 40 },
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      showlegend: false,
                      xaxis: { title: { text: 'Predicted', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                      yaxis: { title: { text: 'Residual', font: { size: 10 } }, gridcolor: '#F1F5F9', zeroline: false },
                    }}
                    useResizeHandler
                    style={{ width: '100%', height: '250px' }}
                    config={{ displayModeBar: false, responsive: true }}
                  />
                </ChartCard>
              )}
            </div>

            {/* Expandable Live Inference Panel */}
            <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
              <button
                onClick={() => setShowPredictPanel((p) => !p)}
                className="w-full px-4 py-3 flex items-center justify-between text-xs font-semibold text-navy-900 hover:bg-slate-50 cursor-pointer"
              >
                <span>Test Model Prediction</span>
                {showPredictPanel ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
              </button>

              {showPredictPanel && (
                <div className="p-4 border-t border-slate-100 space-y-3">
                  <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3 text-xs">
                    {modelFeatures.map((feat) => {
                      const meta = FEATURE_DEFAULTS[feat] || { label: getFeatureLabel(feat, true), defaultVal: 50, min: 0, max: 100, step: 0.5 };
                      return (
                        <div key={feat}>
                          <label className="text-[11px] font-medium text-slate-600 block mb-1">{meta.label}</label>
                          <input
                            type="number"
                            step={meta.step}
                            min={meta.min}
                            max={meta.max}
                            value={inferenceInputs[feat] ?? meta.defaultVal}
                            onChange={(e) => setInferenceInputs({ ...inferenceInputs, [feat]: Number(e.target.value) })}
                            className="w-full border border-slate-200 rounded px-2.5 py-1.5 bg-white font-mono text-xs"
                          />
                        </div>
                      );
                    })}
                  </div>

                  {predictError && <div className="text-xs text-red-600">{predictError}</div>}

                  <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                    <button
                      onClick={handlePredict}
                      disabled={predicting}
                      className="px-4 py-1.5 rounded-md text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 cursor-pointer"
                    >
                      {predicting ? 'Predicting...' : 'Predict'}
                    </button>
                    {predictionOutput && (
                      <div className="space-y-1.5 text-right">
                        <div className="text-xs font-semibold text-navy-900">
                          Predicted Output:{' '}
                          <span className="font-mono text-blue-700">
                            {activeModel.task_type === 'classification'
                              ? Number(predictionOutput.prediction) === 1
                                ? 'High Need / Priority'
                                : 'Standard / Developed'
                              : `${predictionOutput.prediction}${String(activeModel.target_variable).includes('pct') ? '%' : ''}`}
                          </span>
                          {predictionOutput.probabilities && (
                            <span className="text-slate-500 font-normal ml-2">
                              ({((Number(predictionOutput.prediction) === 1
                                ? predictionOutput.probabilities['High Need / Priority']
                                : predictionOutput.probabilities['Standard / Developed']) * 100).toFixed(1)}% probability)
                            </span>
                          )}
                        </div>
                        {predictionOutput.explanation && (
                          <div className="text-[11px] text-slate-500 text-left max-w-lg">
                            {predictionOutput.explanation}
                          </div>
                        )}
                        {Array.isArray(predictionOutput.warnings) && predictionOutput.warnings.length > 0 && (
                          <div className="p-2 rounded bg-amber-50 border border-amber-200 text-amber-800 text-[11px] text-left flex items-start gap-1.5">
                            <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                            <span>{predictionOutput.warnings[0]}</span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="bg-white rounded-lg border border-slate-200 p-12 text-center text-xs text-slate-400">
            Select target variables and features on the left, then click Run Analysis.
          </div>
        )}
      </div>
    </div>
  );
};
