import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { register } from "@/lib/api";
import { useAuthStore } from "@/stores/auth-store";
import type { RegisterRequest } from "@/types";

export function useRegister() {
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);

  return useMutation({
    mutationFn: (payload: RegisterRequest) => register(payload),
    onSuccess: (data) => {
      setSession(data.token, data.user);
      router.push("/");
    },
  });
}
