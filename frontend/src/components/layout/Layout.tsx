import React, { useState, useEffect } from 'react';
import { Outlet, useNavigate } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Navbar } from './Navbar';
import { api } from '@/services/api';

export const Layout: React.FC = () => {
  const [collapsed, setCollapsed] = useState<boolean>(false);
  const [mobileOpen, setMobileOpen] = useState<boolean>(false);
  const [selectedState, setSelectedState] = useState<string>('All');
  const [statesList, setStatesList] = useState<Array<{ name: string; code: string }>>([]);
  const [user, setUser] = useState<any>(() => {
    const raw = localStorage.getItem('user');
    return raw ? JSON.parse(raw) : null;
  });
  const navigate = useNavigate();

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) {
      navigate('/login');
      return;
    }

    api.getMe()
      .then((me) => {
        const synced = { email: me.email, full_name: me.full_name, role: me.role };
        localStorage.setItem('user', JSON.stringify(synced));
        setUser(synced);
      })
      .catch(() => {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        navigate('/login');
      });

    api.getStates()
      .then((data) => setStatesList(data))
      .catch((err) => console.error('Failed to load states:', err));
  }, [navigate]);

  const handleToggleSidebar = () => {
    if (window.innerWidth < 768) {
      setMobileOpen((prev) => !prev);
    } else {
      setCollapsed((prev) => !prev);
    }
  };

  return (
    <div className="flex h-screen bg-slate-50 overflow-hidden text-slate-900">
      <Sidebar
        collapsed={collapsed}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        userRole={user?.role}
        userName={user?.full_name}
      />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Navbar
          onToggleSidebar={handleToggleSidebar}
          selectedState={selectedState}
          onStateChange={setSelectedState}
          statesList={statesList}
          currentUser={user}
        />
        <main className="flex-1 overflow-y-auto p-4 sm:p-5 lg:p-6">
          <div className="max-w-[1440px] mx-auto">
            <Outlet context={{ selectedState, setSelectedState, statesList, currentUser: user }} />
          </div>
        </main>
      </div>
    </div>
  );
};
