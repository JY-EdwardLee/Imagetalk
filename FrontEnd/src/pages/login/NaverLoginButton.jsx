import NaverLogo from "../../assets/Naver.png";

export default function NaverLoginButton({ onClick, className = "" }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-center justify-center gap-3 rounded-lg bg-[#03C75A] px-4 py-3 text-sm font-medium text-white hover:brightness-95 active:brightness-90 ${className}`}
    >
      <img src={NaverLogo} alt="Naver" className="h-5 w-5" />
      <span>네이버 로그인</span>
    </button>
  );
}
