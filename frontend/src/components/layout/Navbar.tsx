import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Menu, ChevronDown, LogOut } from 'lucide-react';

interface NavbarProps {
  onToggleSidebar: () => void;
  selectedState: string;
  onStateChange: (state: string) => void;
  statesList: Array<{ name: string; code: string }>;
  currentUser?: { full_name?: string; role?: string; email?: string } | null;
}

const ROUTE_TITLES: Record<string, { title: string; section: string }> = {
  '/': { title: 'Overview', section: 'Analytics' },
  '/explore': { title: 'Explore Data', section: 'Analytics' },
  '/analysis': { title: 'Data Analysis', section: 'Analytics' },
  '/ml': { title: 'Machine Learning', section: 'Analytics' },
  '/scholarships': { title: 'Scholarship Analysis', section: 'Policy' },
  '/reports': { title: 'Reports', section: 'Exports' },
  '/data-sources': { title: 'Data Sources', section: 'Provenance' },
  '/admin': { title: 'Administration', section: 'Governance' },
};

export const Navbar: React.FC<NavbarProps> = ({
  onToggleSidebar,
  selectedState,
  onStateChange,
  statesList,
  currentUser,
}) => {
  const location = useLocation();
  const navigate = useNavigate();
  const userJson = localStorage.getItem('user');
  const user = currentUser || (userJson ? JSON.parse(userJson) : { full_name: 'Analyst', role: 'Analyst' });
  const routeMeta = ROUTE_TITLES[location.pathname] || { title: 'ScholarInsight', section: 'Platform' };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/login');
  };

  return (
    <header className="h-14 bg-white border-b border-slate-200 px-4 lg:px-6 flex items-center justify-between sticky top-0 z-20 shrink-0">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onToggleSidebar}
          className="p-1.5 rounded-md hover:bg-slate-100 text-slate-600 transition-colors cursor-pointer"
          aria-label="Toggle Navigation"
        >
          <Menu className="w-4 h-4" />
        </button>
        <div className="flex items-center gap-2 text-xs min-w-0">
          <span className="text-slate-400 hidden sm:inline">{routeMeta.section}</span>
          <span className="text-slate-300 hidden sm:inline">/</span>
          <h2 className="text-sm font-semibold text-navy-900 truncate">{routeMeta.title}</h2>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="relative">
          <select
            aria-label="Filter by State or Union Territory"
            value={selectedState}
            onChange={(e) => onStateChange(e.target.value)}
            className="text-xs font-medium bg-slate-50 border border-slate-200 rounded-md px-3 py-1.5 pr-7 focus:outline-none focus:ring-1 focus:ring-blue-600 appearance-none cursor-pointer text-slate-800 max-w-[160px] sm:max-w-none truncate"
          >
            <option value="All">All India</option>
            {statesList.map((st) => (
              <option key={st.code} value={st.name}>
                {st.name}
              </option>
            ))}
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-slate-400 absolute right-2 top-2 pointer-events-none" />
        </div>

        <div className="flex items-center gap-2.5 pl-3 border-l border-slate-200">
          <div className="w-7 h-7 rounded-full bg-navy-900 flex items-center justify-center text-white font-semibold text-[11px] shrink-0">
            {user.full_name?.charAt(0) || 'A'}
          </div>
          <div className="hidden sm:flex items-center gap-2 leading-tight">
            <span className="text-xs font-medium text-slate-800">{user.full_name || 'Analyst'}</span>
            <span
              className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                user.role === 'Admin'
                  ? 'bg-navy-900 text-white'
                  : 'bg-blue-50 text-blue-700 border border-blue-200'
              }`}
            >
              {user.role || 'Analyst'}
            </span>
          </div>
          <button
            onClick={handleLogout}
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-red-700 px-2 py-1 rounded hover:bg-red-50 transition-colors cursor-pointer"
            title="Logout"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Logout</span>
          </button>
        </div>
      </div>
    </header>
  );
};
