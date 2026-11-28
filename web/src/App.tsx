import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { RequireDoctor } from "./components/doctor/RequireDoctor";
import Demo from "./pages/Demo";
import Eval from "./pages/Eval";
import Home from "./pages/Home";
import DoctorAuth from "./pages/doctor/DoctorAuth";
import DoctorConsult from "./pages/doctor/DoctorConsult";
import DoctorDashboard from "./pages/doctor/DoctorDashboard";
import PatientApp from "./pages/patient/PatientApp";

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false } },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/patient" element={<PatientApp />} />
          <Route path="/doctor/login" element={<DoctorAuth />} />
          <Route
            path="/doctor"
            element={
              <RequireDoctor>
                <DoctorDashboard />
              </RequireDoctor>
            }
          />
          <Route
            path="/doctor/:sessionId"
            element={
              <RequireDoctor>
                <DoctorConsult />
              </RequireDoctor>
            }
          />
          <Route path="/demo" element={<Demo />} />
          <Route path="/eval" element={<Eval />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
