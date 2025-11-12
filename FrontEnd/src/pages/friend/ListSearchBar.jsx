// 친구 목록 검색
import "./ListSearchBar.css";

const ListSearchBar = ({ value = "", onChange = () => {} }) => {
  return (
    <div className="list-search">
      <input
        className="list-search__input"
        placeholder="친구를 검색해보세요."
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      {/* <span role="img" aria-label="search">
        🔍
      </span> */}
    </div>
  );
};

export default ListSearchBar;
