export type ProfileUser = {
  id: string;
  full_name: string;
  email: string;
  role: string;
  organization_name: string;
  professional_title?: string | null;
  phone?: string | null;
  profile_photo?: string | null;
};

type ProfileInput = {
  full_name: string;
  professional_title: string;
  phone: string;
};

const BASE = "/api/v1/profile";

async function profileRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...options,
    credentials: "include",
    cache: "no-store",
    signal: AbortSignal.timeout(15000),
  });

  if (!response.ok) {
    if (response.status === 401) {
      window.location.replace("/login");
      throw new Error("Your session has expired.");
    }

    const data = await response.json().catch(() => null);

    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `Request failed (${response.status}).`,
    );
  }

  return response.json() as Promise<T>;
}

export const profileService = {
  getProfile() {
    return profileRequest<ProfileUser>("/me");
  },

  updateProfile(data: ProfileInput) {
    return profileRequest<ProfileUser>("/me", {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    });
  },

  uploadPhoto(file: File) {
    const form = new FormData();

    form.append("file", file);

    return profileRequest<ProfileUser>("/photo", {
      method: "POST",
      body: form,
    });
  },

  changePassword(
    currentPassword: string,
    newPassword: string,
  ) {
    return profileRequest<{ message: string }>("/password", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        current_password: currentPassword,
        new_password: newPassword,
      }),
    });
  },

  photoUrl(filename: string) {
    return `${BASE}/photo?v=${encodeURIComponent(filename)}`;
  },
};
