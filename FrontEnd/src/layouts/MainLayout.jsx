import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import ForceChangePasswordModal from "../components/ForceChangePasswordModal";

export default function MainLayout() {
  const location = useLocation();

  return (
    <div className="dash-layout">
      <Sidebar />
      <main className="dash-main">
        <div className="page-enter" key={location.pathname}>
          <Outlet />
        </div>
      </main>
      {/* Muncul otomatis di atas semua halaman terproteksi kalau akun
          user masih pakai password default (lihat mustChangePassword
          di AuthContext / GET /auth/me). */}
      <ForceChangePasswordModal />
    </div>
  );
}