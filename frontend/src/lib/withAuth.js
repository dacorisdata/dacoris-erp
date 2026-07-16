import { useEffect } from "react";
import { useRouter } from "next/router";
import Cookies from "js-cookie";

export function useRequireAuth() {
  const router = useRouter();
  useEffect(() => {
    const token = Cookies.get("access_token");
    if (!token) router.replace("/login");
  }, [router]);
}

export function getUser() {
  if (typeof window === "undefined") return null;
  try {
    const u = Cookies.get("user");
    return u ? JSON.parse(u) : null;
  } catch {
    return null;
  }
}

export function logout(router) {
  Cookies.remove("access_token");
  Cookies.remove("refresh_token");
  Cookies.remove("user");
  router.replace("/login");
}
