import KakaoLogo from "../../assets/Kakao.png";

export default function KakaoLoginButton({ onClick, className = "" }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-center justify-center gap-3 rounded-lg bg-[#FEE500] px-4 py-3 text-sm font-medium text-[#191600] hover:brightness-95 active:brightness-90 ${className}`}
    >
      <img src={KakaoLogo} alt="Kakao" className="h-5 w-5" />
      <span>카카오 로그인</span>
    </button>
  );
}
