import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { useAuth } from "./context/AuthContext";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Assistant from "./pages/Assistant";
import Documents from "./pages/Documents";
import SearchPage from "./pages/Search";
import Knowledge from "./pages/Knowledge";
import Invoices from "./pages/Invoices";
import Payments from "./pages/Payments";
import Team from "./pages/Team";
import Organization from "./pages/Organization";
import { Spinner } from "./components/ui";

function Protected() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner/>;
  return user ? <Layout/> : <Navigate to="/login" replace/>;
}
export default function App() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner/>;
  return <Routes>
    <Route path="/login" element={user ? <Navigate to="/" replace/> : <Login/>}/>
    <Route element={<Protected/>}>
      <Route index element={<Dashboard/>}/>
      <Route path="/assistant" element={<Assistant/>}/>
      <Route path="/documents" element={<Documents/>}/>
      <Route path="/search" element={<SearchPage/>}/>
      <Route path="/knowledge" element={<Knowledge/>}/>
      <Route path="/invoices" element={<Invoices/>}/>
      <Route path="/payments" element={<Payments/>}/>
      <Route path="/team" element={<Team/>}/>
      <Route path="/organization" element={<Organization/>}/>
    </Route>
    <Route path="*" element={<Navigate to={user ? "/" : "/login"} replace/>}/>
  </Routes>;
}
