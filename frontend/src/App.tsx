
import { BrowserRouter, Routes, Route } from "react-router-dom";

// Public pages
import LandingPage from "./pages/Landing/LandingPage";
import SignupPage from "./pages/Auth/SignupPage";
import LoginPage from "./pages/Auth/LoginPage";
import ForgotPasswordPage from "./pages/Auth/ForgotPasswordPage";

// Protected pages
import DashboardPage from "./pages/Dashboard/DashboardPage";
import DocumentsPage from "./pages/Documents/DocumentsPage";
import ChatPage from "./pages/Chat/ChatPage";
import SemanticSearchPage from "./pages/Search/SemanticSearchPage";
import SummarizationPage from "./pages/Summarization/SummarizationPage";
import DocumentComparisonPage from "./pages/Comparison/DocumentComparisonPage";
import SettingsPage from "./pages/Settings/SettingsPage";

// Authentication
import ProtectedRoute from "./components/auth/ProtectedRoute";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/" element={<LandingPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />

        {/* Protected routes */}
        <Route element={<ProtectedRoute />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/search" element={<SemanticSearchPage />} />
          <Route path="/summarization" element={<SummarizationPage />} />
          <Route path="/comparison" element={<DocumentComparisonPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;