import { createTheme } from "@mui/material/styles";

const theme = createTheme({
  palette: {
    mode: "light",
    primary:   { main: "#1F4E79", contrastText: "#fff" },
    secondary: { main: "#2E75B6" },
    success:   { main: "#1E6B3C" },
    warning:   { main: "#C55A11" },
    error:     { main: "#DC2626" },
    background:{ default: "#F0F4F8", paper: "#ffffff" },
  },
  typography: {
    fontFamily: '"Inter", "Arial", sans-serif',
    h5: { fontWeight: 700 },
    h6: { fontWeight: 600 },
  },
  shape: { borderRadius: 10 },
  components: {
    MuiButton: {
      styleOverrides: {
        root: { textTransform: "none", fontWeight: 600, borderRadius: 8 },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: { borderRadius: 12, boxShadow: "0 2px 12px rgba(0,0,0,0.07)" },
      },
    },
    MuiChip: {
      styleOverrides: { root: { fontWeight: 600 } },
    },
  },
});

export default theme;
