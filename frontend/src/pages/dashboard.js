import { useEffect, useState } from "react";
import { Typography, Box, Paper, Chip, Divider } from "@mui/material";
import PeopleIcon from "@mui/icons-material/People";
import SchoolIcon from "@mui/icons-material/School";
import AccountBalanceIcon from "@mui/icons-material/AccountBalance";
import BadgeIcon from "@mui/icons-material/Badge";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import Layout from "../components/Layout";
import StatCard from "../components/StatCard";
import { sisApi, lmsApi, financeApi, hrApi } from "../lib/api";
import { getUser } from "../lib/withAuth";

const COLORS = ["#1F4E79", "#2E75B6", "#70AD47", "#ED7D31", "#FFC000", "#FF6B6B"];

export default function Dashboard() {
  const [sisStats, setSisStats] = useState(null);
  const [lmsStats, setLmsStats] = useState(null);
  const [finStats, setFinStats] = useState(null);
  const [hrStats, setHrStats] = useState(null);
  const user = typeof window !== "undefined" ? getUser() : null;

  useEffect(() => {
    async function load() {
      try {
        const [s, l, f, h] = await Promise.all([
          sisApi.getStats(),
          lmsApi.getStats(),
          financeApi.getStats(),
          hrApi.getStats(),
        ]);
        setSisStats(s.data);
        setLmsStats(l.data);
        setFinStats(f.data);
        setHrStats(h.data);
      } catch {}
    }
    load();
  }, []);

  const stageData = sisStats?.stages_distribution
    ? Object.entries(sisStats.stages_distribution).map(([k, v]) => ({ name: `S${k}`, value: v }))
    : [];

  const levelData = sisStats?.level_distribution
    ? Object.entries(sisStats.level_distribution).map(([k, v]) => ({ name: k, value: v }))
    : [];

  return (
    <Layout>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>
          Welcome, {user?.full_name || "User"}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          DACORIS Postgraduate Research Management System — Overview
        </Typography>
      </Box>

      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2.5, mb: 3 }}>
        <Box sx={{ flex: "1 1 220px", minWidth: 200 }}>
          <StatCard
            title="Total Students" value={sisStats?.total_students ?? "…"}
            subtitle={`${sisStats?.active_students ?? "—"} active`}
            icon={<PeopleIcon />} color="primary.main"
          />
        </Box>
        <Box sx={{ flex: "1 1 220px", minWidth: 200 }}>
          <StatCard
            title="Programmes" value={lmsStats?.total_programmes ?? "…"}
            subtitle={`${lmsStats?.total_enrolments ?? "—"} enrolments`}
            icon={<SchoolIcon />} color="secondary.main"
          />
        </Box>
        <Box sx={{ flex: "1 1 220px", minWidth: 200 }}>
          <StatCard
            title="Total Revenue (KES)" value={finStats?.total_collected != null ? `${(finStats.total_collected / 1000).toFixed(0)}K` : "…"}
            subtitle={`${finStats?.outstanding_accounts ?? "—"} with balance`}
            icon={<AccountBalanceIcon />} color="success.main"
          />
        </Box>
        <Box sx={{ flex: "1 1 220px", minWidth: 200 }}>
          <StatCard
            title="Staff Members" value={hrStats?.total_staff ?? "…"}
            subtitle={`${hrStats?.total_supervisors ?? "—"} supervisors`}
            icon={<BadgeIcon />} color="warning.main"
          />
        </Box>
      </Box>

      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2.5 }}>
        <Box sx={{ flex: "2 1 480px", minWidth: 320 }}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 2 }}>
              Students by Research Stage
            </Typography>
            {stageData.length > 0 ? (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={stageData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#2E75B6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ height: 220, display: "flex", alignItems: "center", justifyContent: "center" }}>
                <Typography color="text.secondary">Loading…</Typography>
              </Box>
            )}
          </Paper>
        </Box>

        <Box sx={{ flex: "1 1 300px", minWidth: 260 }}>
          <Paper sx={{ p: 3, height: "100%" }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 2 }}>
              Level Distribution
            </Typography>
            {levelData.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={levelData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={70}>
                    {levelData.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <Legend />
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ height: 200, display: "flex", alignItems: "center", justifyContent: "center" }}>
                <Typography color="text.secondary">Loading…</Typography>
              </Box>
            )}
          </Paper>
        </Box>

        <Box sx={{ flex: "1 1 380px", minWidth: 300 }}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1.5 }}>
              Institutions Summary
            </Typography>
            <Divider sx={{ mb: 1.5 }} />
            {sisStats?.institution_breakdown ? (
              Object.entries(sisStats.institution_breakdown).map(([name, count]) => (
                <Box key={name} sx={{ display: "flex", justifyContent: "space-between", py: 0.8 }}>
                  <Typography variant="body2">{name}</Typography>
                  <Chip label={`${count} students`} size="small" color="primary" variant="outlined" />
                </Box>
              ))
            ) : (
              <Typography color="text.secondary" variant="body2">Loading…</Typography>
            )}
          </Paper>
        </Box>

        <Box sx={{ flex: "1 1 380px", minWidth: 300 }}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1.5 }}>
              Finance Summary (KES)
            </Typography>
            <Divider sx={{ mb: 1.5 }} />
            {finStats ? (
              <>
                <Box sx={{ display: "flex", justifyContent: "space-between", py: 0.8 }}>
                  <Typography variant="body2">Total Expected</Typography>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    {finStats.total_expected?.toLocaleString() ?? "—"}
                  </Typography>
                </Box>
                <Box sx={{ display: "flex", justifyContent: "space-between", py: 0.8 }}>
                  <Typography variant="body2">Collected</Typography>
                  <Typography variant="body2" sx={{ fontWeight: 600, color: "success.main" }}>
                    {finStats.total_collected?.toLocaleString() ?? "—"}
                  </Typography>
                </Box>
                <Box sx={{ display: "flex", justifyContent: "space-between", py: 0.8 }}>
                  <Typography variant="body2">Outstanding</Typography>
                  <Typography variant="body2" sx={{ fontWeight: 600, color: "error.main" }}>
                    {finStats.total_outstanding?.toLocaleString() ?? "—"}
                  </Typography>
                </Box>
                <Box sx={{ display: "flex", justifyContent: "space-between", py: 0.8 }}>
                  <Typography variant="body2">Fully Paid</Typography>
                  <Chip label={`${finStats.fully_paid_count ?? "—"} students`} size="small" color="success" variant="outlined" />
                </Box>
              </>
            ) : (
              <Typography color="text.secondary" variant="body2">Loading…</Typography>
            )}
          </Paper>
        </Box>
      </Box>
    </Layout>
  );
}
