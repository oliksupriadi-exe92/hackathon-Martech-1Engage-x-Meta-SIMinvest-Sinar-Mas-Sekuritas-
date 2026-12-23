/** App Layout with sidebar navigation */

import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useState } from 'react';
import { cn } from '@/utils/helpers';
import {
  BarChart3,
  FileText,
  MessageSquare,
  ListChecks,
  TrendingUp,
  Menu,
  ChevronLeft,
  Settings,
  HelpCircle
} from 'lucide-react';
import { SimulationBanner } from '@/components/common';

export type UserRole = 'investment_user' | 'cs_kyc_staff' | 'admin_marketing';

interface NavItem {
  path: string;
  label: string;
  icon: React.ReactNode;
  roles: UserRole[];
}

const NAV_ITEMS: NavItem[] = [
  { path: '/dashboard', label: 'Dashboard Funnel', icon: <BarChart3 className="h-5 w-5" />, roles: ['cs_kyc_staff', 'admin_marketing'] },
  { path: '/cases', label: 'Daftar Kasus Recovery', icon: <FileText className="h-5 w-5" />, roles: ['cs_kyc_staff', 'admin_marketing'] },
  { path: '/simulator', label: 'WhatsApp Simulator', icon: <MessageSquare className="h-5 w-5" />, roles: ['investment_user', 'cs_kyc_staff', 'admin_marketing'] },
  { path: '/queue', label: 'Recovery Queue', icon: <ListChecks className="h-5 w-5" />, roles: ['cs_kyc_staff', 'admin_marketing'] },
  { path: '/impact', label: 'Laporan Dampak', icon: <TrendingUp className="h-5 w-5" />, roles: ['cs_kyc_staff', 'admin_marketing'] },
];

interface AppLayoutProps {
  userRole: UserRole;
  userName: string;
  onRoleChange?: (role: UserRole) => void;
  children?: React.ReactNode;
}

export function AppLayout({ userRole, userName, onRoleChange, children }: AppLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const filteredNavItems = NAV_ITEMS.filter(item => item.roles.includes(userRole));

  const handleNavClick = (path: string) => {
    navigate(path);
    if (window.innerWidth < 1024) {
      setSidebarOpen(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed lg:static inset-y-0 left-0 z-50 bg-white border-r border-slate-200 transition-all duration-300 flex flex-col',
          collapsed ? 'w-16' : 'w-64',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
        aria-label="Navigasi utama"
      >
        {/* Header */}
        <div className={cn('p-4 border-b border-slate-100 flex items-center justify-between', collapsed && 'justify-center')}>
          {!collapsed && (
            <div className="flex items-center gap-3 min-w-0 flex-1">
              <div className="h-8 w-8 rounded-lg bg-brand-700 flex items-center justify-center">
                <svg className="h-5 w-5 text-white" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
                </svg>
              </div>
              <div className="min-w-0">
                <h1 className="font-semibold text-slate-900 truncate">SIM Recovery Agent</h1>
                <p className="text-xs text-slate-500 truncate">SIMinvest Prototype</p>
              </div>
            </div>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 lg:hidden"
            aria-label={collapsed ? 'Buka sidebar' : 'Tutup sidebar'}
          >
            {collapsed ? <ChevronLeft className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {/* Simulation Banner */}
        <div className="px-4 py-2" aria-hidden="true">
          <SimulationBanner variant="inline" />
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Menu navigasi">
          {filteredNavItems.map((item) => {
            const isActive = location.pathname === item.path || location.pathname.startsWith(item.path + '/');
            return (
              <button
                key={item.path}
                onClick={() => handleNavClick(item.path)}
                className={cn(
                  'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  'focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2',
                  isActive
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
                  collapsed && 'justify-center'
                )}
                aria-current={isActive ? 'page' : undefined}
                title={collapsed ? item.label : undefined}
              >
                <span className={cn('flex-shrink-0', isActive && 'text-brand-600')}>{item.icon}</span>
                {!collapsed && <span className="truncate">{item.label}</span>}
              </button>
            );
          })}
        </nav>

        {/* Footer */}
        <div className="p-4 border-t border-slate-100" hidden={collapsed}>
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-full bg-brand-100 flex items-center justify-center text-brand-700 font-medium">
              {userName.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-slate-900 truncate">{userName}</p>
              <p className="text-xs text-slate-500 capitalize">{userRole.replace('_', ' ')}</p>
            </div>
          </div>

          <div className="mt-3 flex items-center gap-2">
            {onRoleChange && (
              <select
                value={userRole}
                onChange={(e) => onRoleChange(e.target.value as UserRole)}
                className="flex-1 px-2 py-1.5 text-xs border border-slate-200 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-brand-500"
                aria-label="Ganti peran"
              >
                <option value="investment_user">Pendaftar</option>
                <option value="cs_kyc_staff">Staf CS/KYC</option>
                <option value="admin_marketing">Admin/Marketing</option>
              </select>
            )}
            <button className="p-1.5 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100" aria-label="Pengaturan">
              <Settings className="h-4 w-4" />
            </button>
            <button className="p-1.5 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100" aria-label="Bantuan">
              <HelpCircle className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className={cn('flex-1 lg:ml-0 transition-all duration-300 min-w-0')}>
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-white border-b border-slate-200 lg:hidden">
          <div className="flex items-center justify-between p-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="p-2 rounded-lg text-slate-500 hover:bg-slate-100"
              aria-label="Buka menu"
            >
              <Menu className="h-6 w-6" />
            </button>
            <h1 className="font-semibold text-slate-900">SIM Recovery Agent</h1>
            <div className="w-10" />
          </div>
          <SimulationBanner variant="inline" className="mx-4 mb-2" />
        </header>

        {/* Page content */}
        <div className="p-4 lg:p-6">
          {children || <Outlet />}
        </div>
      </main>
    </div>
  );
}