import { Link, Route, Routes } from "react-router-dom";
import Shell from "./components/layout/Shell";
import Workspace from "./pages/Workspace";
import MemoryExplorer from "./pages/MemoryExplorer";
import CreateMemory from "./pages/CreateMemory";
import MemoryDetails from "./pages/MemoryDetails";
import Search from "./pages/Search";
import FailureIntelligence from "./pages/FailureIntelligence";
import Briefing from "./pages/Briefing";
import Handoffs from "./pages/Handoffs";
import Settings from "./pages/Settings";
import { EmptyState } from "./components/common/States";
import AuthGate from "./components/AuthGate";

export default function App() {
  return (
    <AuthGate><Routes>
      <Route element={<Shell />}>
        <Route index element={<Workspace />} />
        <Route path="memories" element={<MemoryExplorer />} />
        <Route path="memories/new" element={<CreateMemory />} />
        <Route path="memories/:memoryId" element={<MemoryDetails />} />
        <Route path="search" element={<Search />} />
        <Route path="analyze" element={<FailureIntelligence />} />
        <Route path="failures" element={<FailureIntelligence />} />
        <Route path="briefing" element={<Briefing />} />
        <Route path="handoffs" element={<Handoffs />} />
        <Route path="settings" element={<Settings />} />
        <Route
          path="*"
          element={
            <div className="page">
              <EmptyState title="No such page">
                <Link to="/" className="link-btn">Return to the workspace</Link>
              </EmptyState>
            </div>
          }
        />
      </Route>
    </Routes></AuthGate>
  );
}
