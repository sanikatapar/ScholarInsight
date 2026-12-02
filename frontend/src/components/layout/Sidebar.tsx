import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Compass,
  BarChart3,
  Cpu,
  GraduationCap,
  FileSpreadsheet,
  ShieldCheck,
  Database,
  LogOut,
  X,
} from 'lucide-react';

interface SidebarProps {
  collapsed: boolean;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  userRole?: string;
  userName?: string;
}

export const Sidebar: React.FC<SidebarProps> = ({
  collapsed,
  mobileOpen,
  onCloseMobile,
  userRole,
  userName,
}) => {
  const navigate = useNavigate();
  const userJson = localStorage.getItem('user');
  const storedUser = userJson ? JSON.parse(userJson) : null;
  const effectiveRole = userRole || storedUser?.role || 'Analyst';
  const effectiveName = userName || storedUser?.full_name || 'User';
  const isAdmin = effectiveRole === 'Admin';

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/login');
  };

  const navItems = [
    { name: 'Overview', path: '/', icon: LayoutDashboard },
    { name: 'Explore Data', path: '/explore', icon: Compass },
    { name: 'Data Analysis', path: '/analysis', icon: BarChart3 },
    { name: 'Machine Learning', path: '/ml', icon: Cpu },
    { name: 'Scholarship Analysis', path: '/scholarships', icon: GraduationCap },
    { name: 'Reports', path: '/reports', icon: FileSpreadsheet },
  ];

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 px-3 py-2 rounded-md text-[13px] font-medium transition-colors ${
      isActive
        ? 'bg-navy-900 text-white font-semibold'
        : 'text-slate-600 hover:text-navy-900 hover:bg-slate-100'
    } ${collapsed ? 'md:justify-center md:px-0' : ''}`;

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-slate-900/25 z-30 md:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed md:static inset-y-0 left-0 bg-white border-r border-slate-200 flex flex-col transition-all duration-200 z-40 select-none ${
          mobileOpen ? 'translate-x-0 w-60' : '-translate-x-full md:translate-x-0'
        } ${collapsed ? 'md:w-16' : 'md:w-60'}`}
      >
        {/* Brand Header */}
        <div className="h-14 px-4 border-b border-slate-200 flex items-center justify-between shrink-0">
          <div className={`flex items-center gap-2.5 min-w-0 ${collapsed ? 'md:mx-auto' : ''}`}>
            <div className="w-7 h-7 rounded bg-navy-900 flex items-center justify-center text-white font-bold text-xs shrink-0">
              SI
            </div>
            <span className={`text-sm font-bold tracking-tight text-navy-900 truncate ${collapsed ? 'md:hidden' : ''}`}>
              ScholarInsight
            </span>
          </div>
          <button
            onClick={onCloseMobile}
            className="p-1 text-slate-400 hover:text-slate-700 md:hidden cursor-pointer"
            aria-label="Close Sidebar"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Main Navigation */}
        <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/'}
                onClick={onCloseMobile}
                title={collapsed ? item.name : undefined}
                className={linkClass}
              >
                {({ isActive }) => (
                  <>
                    <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                    <span className={`truncate ${collapsed ? 'md:hidden' : ''}`}>{item.name}</span>
                  </>
                )}
              </NavLink>
            );
          })}

          {isAdmin && (
            <div className="pt-2 mt-2 border-t border-slate-100">
              <NavLink
                to="/admin"
                onClick={onCloseMobile}
                title={collapsed ? 'Administration' : undefined}
                className={linkClass}
              >
                {({ isActive }) => (
                  <>
                    <ShieldCheck className={`w-4 h-4 shrink-0 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                    <span className={`truncate ${collapsed ? 'md:hidden' : ''}`}>Administration</span>
                  </>
                )}
              </NavLink>
            </div>
          )}
        </nav>

        {/* Footer: Sources, Profile & Sign Out */}
        <div className="px-2.5 py-3 border-t border-slate-200 space-y-1">
          <NavLink
            to="/data-sources"
            onClick={onCloseMobile}
            title={collapsed ? 'Data Sources' : undefined}
            className={linkClass}
          >
            {({ isActive }) => (
              <>
                <Database className={`w-4 h-4 shrink-0 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                <span className={`truncate ${collapsed ? 'md:hidden' : ''}`}>Data Sources</span>
              </>
            )}
          </NavLink>

          <div
            className={`flex items-center justify-between gap-2 px-2.5 py-2 rounded-md bg-slate-50 border border-slate-100 ${
              collapsed ? 'md:hidden' : ''
            }`}
          >
            <div className="flex items-center gap-2 min-w-0">
              <div className="w-6 h-6 rounded-full bg-navy-900 text-white text-[10px] font-semibold flex items-center justify-center shrink-0">
                {effectiveName.charAt(0)}
              </div>
              <div className="min-w-0">
                <div className="text-xs font-medium text-navy-900 truncate">{effectiveName}</div>
                <div className="text-[10px] text-slate-500">{effectiveRole}</div>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              aria-label="Sign Out"
              className="p-1 text-slate-400 hover:text-red-600 transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
};
