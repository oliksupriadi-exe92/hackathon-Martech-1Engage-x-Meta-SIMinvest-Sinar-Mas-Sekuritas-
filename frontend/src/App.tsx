/** Main App with routing */

import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from '@/components/layout/AppLayout';
import { Dashboard } from '@/pages/Dashboard';
import { Cases } from '@/pages/Cases';
import { CaseDetail } from '@/pages/CaseDetail';
import { Simulator } from '@/pages/Simulator';
import { RecoveryQueue } from '@/pages/RecoveryQueue';
import { ImpactReport } from '@/pages/ImpactReport';
import { useState } from 'react';

export type UserRole = 'investment_user' | 'cs_kyc_staff' | 'admin_marketing';

function App() {
  const [userRole, setUserRole] = useState<UserRole>('cs_kyc_staff');
  const [userName, setUserName] = useState('Budi Santoso');

  const roleUsers: Record<UserRole, string> = {
    investment_user: 'Andi Wijaya',
    cs_kyc_staff: 'Budi Santoso',
    admin_marketing: 'Citra Dewi',
  };

  const handleRoleChange = (role: UserRole) => {
    setUserRole(role);
    setUserName(roleUsers[role]);
  };

  return (
    <AppLayout userRole={userRole} userName={userName} onRoleChange={handleRoleChange}>
      <Routes>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/cases" element={<Cases />} />
        <Route path="/cases/:id" element={<CaseDetail />} />
        <Route path="/simulator" element={<Simulator />} />
        <Route path="/queue" element={<RecoveryQueue />} />
        <Route path="/impact" element={<ImpactReport />} />
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AppLayout>
  );
}

export default App;