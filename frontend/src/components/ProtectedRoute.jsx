import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";


export default function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="route-loader">Loading secure session...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/" replace state={{ from: location }} />;
  }

  return children;
}
