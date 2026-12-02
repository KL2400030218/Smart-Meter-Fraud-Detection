import { BrowserRouter, Routes, Route } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Meters from "./pages/Meters.jsx";
import MeterDetail from "./pages/MeterDetail.jsx";
import FraudDetection from "./pages/FraudDetection.jsx";
import FraudRecords from "./pages/FraudRecords.jsx";
import BlockchainRecords from "./pages/BlockchainRecords.jsx";
import Verification from "./pages/Verification.jsx";
import MLModel from "./pages/MLModel.jsx";
import About from "./pages/About.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/meters" element={<Meters />} />
          <Route path="/meters/:meterId" element={<MeterDetail />} />
          <Route path="/fraud-detection" element={<FraudDetection />} />
          <Route path="/fraud-records" element={<FraudRecords />} />
          <Route path="/blockchain" element={<BlockchainRecords />} />
          <Route path="/verification" element={<Verification />} />
          <Route path="/model" element={<MLModel />} />
          <Route path="/about" element={<About />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
