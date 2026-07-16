import { useEffect } from "react";
import { useRouter } from "next/router";
import Cookies from "js-cookie";

export default function Home() {
  const router = useRouter();
  useEffect(() => {
    const token = Cookies.get("access_token");
    router.replace(token ? "/dashboard" : "/login");
  }, [router]);
  return null;
}
