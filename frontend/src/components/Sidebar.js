import { useRouter } from "next/router";
import {
  Drawer, Box, List, ListItem, ListItemButton, ListItemIcon,
  ListItemText, Typography, Divider, Tooltip,
} from "@mui/material";
import PeopleIcon from "@mui/icons-material/People";
import SchoolIcon from "@mui/icons-material/School";
import AccountBalanceIcon from "@mui/icons-material/AccountBalance";
import BadgeIcon from "@mui/icons-material/Badge";
import CardGiftcardIcon from "@mui/icons-material/CardGiftcard";
import DashboardIcon from "@mui/icons-material/Dashboard";
import ApiIcon from "@mui/icons-material/Api";
import LogoutIcon from "@mui/icons-material/Logout";
import { logout, getUser } from "../lib/withAuth";

const WIDTH = 240;

const NAV = [
  { label: "Dashboard",  href: "/dashboard",   icon: <DashboardIcon />,       roles: null },
  { label: "SIS — Students",     href: "/sis",  icon: <PeopleIcon />,          roles: null },
  { label: "LMS — Programmes",   href: "/lms",  icon: <SchoolIcon />,          roles: null },
  { label: "Finance",            href: "/finance", icon: <AccountBalanceIcon />, roles: null },
  { label: "HR & Staff",         href: "/hr",   icon: <BadgeIcon />,           roles: null },
  { label: "Grants",             href: "/grants", icon: <CardGiftcardIcon />,  roles: null },
  { label: "RMS API Docs",       href: "/api-info", icon: <ApiIcon />,         roles: ["super_admin","institution_admin"] },
];

export default function Sidebar() {
  const router = useRouter();
  const user = getUser();

  const items = NAV.filter(n => !n.roles || (user && n.roles.includes(user.role)));

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: WIDTH,
        flexShrink: 0,
        "& .MuiDrawer-paper": {
          width: WIDTH,
          boxSizing: "border-box",
          background: "#1F4E79",
          color: "#fff",
          borderRight: "none",
        },
      }}
    >
      <Box sx={{ p: 2.5, pb: 1.5 }}>
        <Typography variant="h6" sx={{ color: "#fff", fontWeight: 800, letterSpacing: 0.5 }}>
          DACORIS ERP
        </Typography>
        <Typography variant="caption" sx={{ color: "#90CAF9", display: "block" }}>
          {user?.full_name || "Loading..."}
        </Typography>
        <Typography variant="caption" sx={{ color: "#64B5F6", textTransform: "uppercase", fontSize: 10 }}>
          {user?.role?.replace(/_/g, " ")}
        </Typography>
      </Box>
      <Divider sx={{ borderColor: "rgba(255,255,255,0.15)" }} />

      <List sx={{ mt: 1, flexGrow: 1 }}>
        {items.map((item) => {
          const active = router.pathname.startsWith(item.href);
          return (
            <ListItem key={item.href} disablePadding>
              <ListItemButton
                onClick={() => router.push(item.href)}
                sx={{
                  mx: 1, borderRadius: 2, mb: 0.3,
                  background: active ? "rgba(255,255,255,0.15)" : "transparent",
                  "&:hover": { background: "rgba(255,255,255,0.1)" },
                }}
              >
                <ListItemIcon sx={{ color: active ? "#fff" : "#90CAF9", minWidth: 36 }}>
                  {item.icon}
                </ListItemIcon>
                <ListItemText
                  primary={item.label}
                  primaryTypographyProps={{
                    fontSize: 13, fontWeight: active ? 700 : 400,
                    color: active ? "#fff" : "#90CAF9",
                  }}
                />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>

      <Divider sx={{ borderColor: "rgba(255,255,255,0.15)" }} />
      <List>
        <ListItem disablePadding>
          <ListItemButton
            onClick={() => logout(router)}
            sx={{ mx: 1, borderRadius: 2, mb: 1, "&:hover": { background: "rgba(255,255,255,0.1)" } }}
          >
            <ListItemIcon sx={{ color: "#ef9a9a", minWidth: 36 }}><LogoutIcon /></ListItemIcon>
            <ListItemText primary="Sign out" primaryTypographyProps={{ fontSize: 13, color: "#ef9a9a" }} />
          </ListItemButton>
        </ListItem>
      </List>
    </Drawer>
  );
}
