import GoogleLogo from "../../assets/Google.png";

export default function GoogleLoginButton({ onClick, className = "" }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-center justify-center gap-3 rounded-lg border border-[#4285F4] bg-white px-4 py-3 text-sm font-medium text-[#1a73e8] hover:bg-[#E8F0FE] active:bg-[#D2E3FC] ${className}`}
    >
      <img src={GoogleLogo} alt="Google" className="h-5 w-5" />
      <span className="text-[0.8125rem] sm:text-szm">Sign in with Google</span>
    </button>
  );
}
