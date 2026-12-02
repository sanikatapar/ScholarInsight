import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/layout/Layout';
import { Login } from './pages/Login';

import { ExecutiveDashboard } from './pages/ExecutiveDashboard';
import { ExploreData } from './pages/ExploreData';
import { DataAnalysis } from './pages/DataAnalysis';
import { AdvancedAnalytics } from './pages/AdvancedAnalytics';
import { ScholarshipAnalysis } from './pages/ScholarshipAnalysis';
import { ReportsExports } from './pages/ReportsExports';
import { DataSources } from './pages/DataSources';
import { Administration } from './pages/Administration';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />

        <Route path="/" element={<Layout />}>
          <Route index element={<ExecutiveDashboard />} />
          <Route path="explore" element={<ExploreData />} />
          <Route path="analysis" element={<DataAnalysis />} />
          <Route path="ml" element={<AdvancedAnalytics />} />
          <Route path="scholarships" element={<ScholarshipAnalysis />} />
          <Route path="reports" element={<ReportsExports />} />
          <Route path="data-sources" element={<DataSources />} />
          <Route path="admin" element={<Administration />} />

          {/* Clean Redirects for Legacy Routes */}
          <Route path="advanced" element={<Navigate to="/ml" replace />} />
          <Route path="ml-studio" element={<Navigate to="/ml?tab=classification" replace />} />
          <Route path="clustering" element={<Navigate to="/ml?tab=clustering" replace />} />
          <Route path="anomalies" element={<Navigate to="/analysis?tab=outliers" replace />} />
          <Route path="funding-reports" element={<Navigate to="/reports" replace />} />
          <Route path="funding" element={<Navigate to="/scholarships?tab=simulation" replace />} />
          <Route path="eligibility" element={<Navigate to="/scholarships?tab=eligibility" replace />} />
          <Route path="districts" element={<Navigate to="/explore?tab=districts" replace />} />
          <Route path="education" element={<Navigate to="/explore?tab=higher" replace />} />
          <Route path="statistics" element={<Navigate to="/analysis?tab=descriptive" replace />} />
          <Route path="eda" element={<Navigate to="/analysis?tab=distribution" replace />} />
          <Route path="datasets" element={<Navigate to="/data-sources" replace />} />
          <Route path="users" element={<Navigate to="/admin?tab=users" replace />} />
          <Route path="audit" element={<Navigate to="/admin?tab=monitoring" replace />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
