import { Box } from "@mui/material";
import Sidebar from "./Sidebar";
import { useRequireAuth } from "../lib/withAuth";

export default function Layout({ children }) {
  useRequireAuth();
  return (
    <Box sx={{ display: "flex", minHeight: "100vh", background: "#F0F4F8" }}>
      <Sidebar />
      <Box component="main" sx={{ flexGrow: 1, p: 3, overflow: "auto" }}>
        {children}
      </Box>
    </Box>
  );
}
