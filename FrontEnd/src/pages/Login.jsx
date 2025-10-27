import GoogleLoginButton from "../components/GoogleLoginButton.jsx";
import KakaoLoginButton from "../components/KakaoLoginButton.jsx";
import NaverLoginButton from "../components/NaverLoginButton.jsx";

export default function Login() {
  const handleGoogle = () => console.log("Google login clicked");
  const handleKakao = () => console.log("Kakao login clicked");
  const handleNaver = () => console.log("Naver login clicked");

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-100">
      <div className="w-full max-w-sm rounded-2xl p-8 shadow-md bg-white">
        <div className="text-center">
          <h1 className="text-2xl font-bold">로그인</h1>
          <p className="mt-2 text-gray-600 text-sm">
            소셜 계정으로 간편하게 시작하세요
          </p>
        </div>
        <div className="mt-6 space-y-3">
          <GoogleLoginButton onClick={handleGoogle} />
          <KakaoLoginButton onClick={handleKakao} />
          <NaverLoginButton onClick={handleNaver} />
        </div>
      </div>
    </div>
  );
}
