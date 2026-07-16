import { useState } from "react";
import { useRouter } from "next/router";
import {
  Box, Card, CardContent, TextField, Button, Typography,
  Alert, CircularProgress, InputAdornment, IconButton,
} from "@mui/material";
import VisibilityIcon from "@mui/icons-material/Visibility";
import VisibilityOffIcon from "@mui/icons-material/VisibilityOff";
import Cookies from "js-cookie";
import { authApi } from "../lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleLogin(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await authApi.login(email, password);
      Cookies.set("access_token", data.access_token, { expires: 1 / 48 });
      Cookies.set("refresh_token", data.refresh_token, { expires: 7 });
      Cookies.set("user", JSON.stringify({
        id: data.user_id, role: data.role,
        institution_id: data.institution_id, full_name: data.full_name,
      }), { expires: 7 });
      router.replace("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed. Check your credentials.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Box
      sx={{
        minHeight: "100vh", display: "flex", alignItems: "center",
        justifyContent: "center",
        background: "linear-gradient(135deg, #1F4E79 0%, #2E75B6 100%)",
      }}
    >
      <Card sx={{ width: 420, mx: 2 }}>
        <CardContent sx={{ p: 4 }}>
          <Box sx={{ textAlign: "center", mb: 3 }}>
            <Typography variant="h5" color="primary" sx={{ fontWeight: 800 }}>
              DACORIS ERP
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              Postgraduate Research Management System
            </Typography>
          </Box>

          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

          <form onSubmit={handleLogin}>
            <TextField
              fullWidth label="Institutional Email" type="email"
              value={email} onChange={(e) => setEmail(e.target.value)}
              required sx={{ mb: 2 }}
              placeholder="stephen.gaita@ascensiondynamics.co"
            />
            <TextField
              fullWidth label="Password" type={showPw ? "text" : "password"}
              value={password} onChange={(e) => setPassword(e.target.value)}
              required sx={{ mb: 3 }}
              InputProps={{
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton onClick={() => setShowPw(!showPw)} edge="end">
                      {showPw ? <VisibilityOffIcon /> : <VisibilityIcon />}
                    </IconButton>
                  </InputAdornment>
                ),
              }}
            />
            <Button
              fullWidth variant="contained" type="submit"
              size="large" disabled={loading}
              sx={{ py: 1.4, fontSize: 15 }}
            >
              {loading ? <CircularProgress size={22} color="inherit" /> : "Sign In"}
            </Button>
          </form>

          <Box sx={{ mt: 3, p: 2, background: "#F0F4F8", borderRadius: 2 }}>
            <Typography variant="caption" color="text.secondary" display="block" sx={{ fontWeight: 600, mb: 0.5 }}>
              Demo credentials
            </Typography>
            <Typography variant="caption" display="block">Super Admin: admin@dacoris.com / Admin@1234</Typography>
            <Typography variant="caption" display="block">Student: stephen.gaita@ascensiondynamics.co / Student@1234</Typography>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
}
