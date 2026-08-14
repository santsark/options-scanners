import "@/App.css";
import { BrowserRouter, Routes, Route, useLocation, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider } from "@/context/AuthContext";
import { WatchlistProvider } from "@/context/WatchlistContext";
import Scanner from "@/pages/Scanner";
import Login from "@/pages/Login";
import AuthCallback from "@/pages/AuthCallback";
import ProtectedRoute from "@/components/ProtectedRoute";

function AppRouter() {
  const location = useLocation(); // reactive - do not use window.location.hash
  // Detect OAuth callback SYNCHRONOUSLY during render (prevents race conditions).
  if (location.hash?.includes('session_id=')) {
    return <AuthCallback />;
  }
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/scanner" replace />} />
      <Route path="/login" element={<Login />} />
      <Route
        path="/scanner"
        element={<ProtectedRoute><Scanner /></ProtectedRoute>}
      />
      <Route path="*" element={<Navigate to="/scanner" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <WatchlistProvider>
            <AppRouter />
          </WatchlistProvider>
        </AuthProvider>
      </BrowserRouter>
      <Toaster position="top-right" richColors theme="dark" />
    </div>
  );
}

export default App;
