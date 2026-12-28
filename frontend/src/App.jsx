import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import NewVendor from "./pages/NewVendor.jsx";
import ApplicationDetail from "./pages/ApplicationDetail.jsx";

export default function App() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const onChange = () => setHash(location.hash);
    addEventListener("hashchange", onChange);
    return () => removeEventListener("hashchange", onChange);
  }, []);
  const id = hash.match(/^#\/app\/(.+)$/)?.[1];
  return (
    <>
      <nav><strong>VendorFlow AI</strong><a href="#/">Dashboard</a><a href="#/new">New vendor</a></nav>
      <main>{id ? <ApplicationDetail key={id} id={id} /> : hash === "#/new" ? <NewVendor /> : <Dashboard />}</main>
    </>
  );
}
