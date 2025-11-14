// 프로필 상세보기 (나, 친구)
import ProfileImage from '../../components/ProfileImage';
import './ProfileDetailModal.css';
import { useState } from 'react';

const Row = ({ label, children }) => (
   <div className="profiledetail__row">
      <div style={{ fontWeight: 700 }}>{label}</div>
      <div>{children}</div>
   </div>
);

const LANGUAGE_LABELS = {
   ko: '한국어',
   en: 'English',
   ja: '日本語',
   'zh-CN': '中文(简体)',
   'zh-TW': '中文(繁体)',
   vi: 'Tiếng Việt',
   id: 'Bahasa Indonesia',
   th: 'ภาษาไทย',
   de: 'Deutsch',
   fr: 'Français',
   es: 'Español',
};

const ProfileDetailModal = ({
   user,
   isSelf = false,
   readOnlySelf = false,
   onClose = () => {},
   onSaveSelf = () => {},
   onDeleteSelf = () => {},
   onDeleteFriend = () => {},
   onStartDM = () => {},
   isFriend = true,
   onRequestFriend = () => {},
   hideDeleteFriend = false,
   isPending = false,
   hideDMButton = false,
}) => {
   const email = user?.email || user?.user_info?.email || '';
   const name = user?.name || '';
   const nickname = user?.nickname || name;
   const currentImage = user?.profile_image || '';
   const language = user?.language || 'ko';
   const languageLabel = LANGUAGE_LABELS[language] ?? language;

   // 편집 상태(본인일 때만 사용)
   const [editNickname, setEditNickname] = useState(nickname);
   const [editEmail, setEditEmail] = useState(email);
   const [image, setImage] = useState(currentImage);
   const [isEditing, setIsEditing] = useState(false);
   const [editLanguage, setEditLanguage] = useState(language);
   const [imageFile, setImageFile] = useState(null);

   const onPickFile = e => {
      const file = e.target.files?.[0];
      if (!file) return;
      setImageFile(file);
      const reader = new FileReader();
      reader.onload = () => {
         if (typeof reader.result === 'string') {
            setImage(reader.result);
         }
      };
      reader.readAsDataURL(file);
   };

   return (
      <div className="profiledetail-backdrop" onClick={onClose}>
         <div className="profiledetail" onClick={e => e.stopPropagation()}>
            <div className="profiledetail__head">
               <strong>프로필</strong>
               <button className="profiledetail__btn" onClick={onClose} aria-label="닫기">
                  ×
               </button>
            </div>
            <div className="profiledetail__body">
               <div
                  style={{
                     display: 'flex',
                     flexDirection: 'column',
                     alignItems: 'center',
                     gap: 8,
                  }}>
                  <div className="profiledetail__avatar">
                     <ProfileImage
                        name={isSelf ? editNickname : nickname}
                        src={isSelf ? image : currentImage}
                        size={96}
                     />
                     {isSelf && isEditing && !readOnlySelf && (
                        <label className="profiledetail__avatar-edit" title="이미지 변경">
                           <input type="file" accept="image/*" onChange={onPickFile} style={{ display: 'none' }} />
                        </label>
                     )}
                  </div>
                  {isSelf && isEditing && !readOnlySelf ? (
                     <input
                        className="profiledetail__input"
                        placeholder="닉네임"
                        value={editNickname}
                        onChange={e => setEditNickname(e.target.value)}
                        style={{ textAlign: 'center' }}
                     />
                  ) : (
                     <div style={{ fontWeight: 600 }}>{nickname}</div>
                  )}
               </div>

               <Row label="이메일">
                  {isSelf ? (
                     isEditing && !readOnlySelf ? (
                        <input
                           className="profiledetail__input"
                           placeholder="이메일"
                           value={editEmail}
                           onChange={e => setEditEmail(e.target.value)}
                           style={{ width: '100%' }}
                        />
                     ) : (
                        <span>{editEmail}</span>
                     )
                  ) : (
                     email
                  )}
               </Row>

               {/* 언어 */}
               <Row label="언어">
                  {isSelf ? (
                     isEditing && !readOnlySelf ? (
                        <select
                           className="profiledetail__input"
                           value={editLanguage}
                           onChange={e => setEditLanguage(e.target.value)}
                           style={{ width: 160 }}>
                           <option value="ko">한국어</option>
                           <option value="en">English</option>
                           <option value="ja">日本語</option>
                           <option value="zh-CN">中文(简体)</option>
                           <option value="zh-TW">中文(繁体)</option>
                           <option value="vi">Tiếng Việt</option>
                           <option value="id">Bahasa Indonesia</option>
                           <option value="th">ภาษาไทย</option>
                           <option value="de">Deutsch</option>
                           <option value="fr">Français</option>
                           <option value="es">Español</option>
                        </select>
                     ) : (
                        <span>{languageLabel}</span>
                     )
                  ) : (
                     <span>{languageLabel}</span>
                  )}
               </Row>

               {isSelf ? (
                  isEditing && !readOnlySelf ? (
                     <div className="profiledetail__actions profiledetail__actions--right">
                        <button
                           className="profiledetail__btn profiledetail__btn--primary"
                           onClick={() => {
                              onSaveSelf({
                                 nickname: editNickname,
                                 email: editEmail,
                                 language: editLanguage,
                                 profile_image: image,
                                 profileImageFile: imageFile,
                              });
                              setIsEditing(false);
                              setImageFile(null);
                           }}>
                           저장
                        </button>
                        <button
                           className="profiledetail__btn profiledetail__btn--danger"
                           onClick={() => onDeleteSelf()}>
                           회원 탈퇴
                        </button>
                     </div>
                  ) : (
                     <div className="profiledetail__actions profiledetail__actions--right">
                        {!readOnlySelf && (
                           <button
                              className="profiledetail__btn"
                              onClick={() => {
                                 setEditNickname(nickname);
                                 setEditEmail(email);
                                 setEditLanguage(language);
                                 setImage(currentImage);
                                 setImageFile(null);
                                 setIsEditing(true);
                              }}>
                              편집
                           </button>
                        )}
                     </div>
                  )
               ) : (
                  isFriend ? (
                     <div className="profiledetail__actions profiledetail__actions--right profiledetail__actions--friend">
                        {!hideDMButton && (
                           <button className="profiledetail__btn" onClick={() => onStartDM(user)}>
                              1:1 대화하기
                           </button>
                        )}
                        {!hideDeleteFriend && (
                           <button
                              className="profiledetail__btn profiledetail__btn--danger"
                              onClick={() => onDeleteFriend(user?.friend_id)}>
                              친구 삭제
                           </button>
                        )}
                     </div>
                  ) : (
                     <div className="profiledetail__actions profiledetail__actions--right">
                        {isPending ? (
                           <button
                              className="profiledetail__btn profiledetail__btn--primary"
                              disabled
                           >
                              친구 요청중...
                           </button>
                        ) : (
                           <button
                              className="profiledetail__btn profiledetail__btn--primary"
                              onClick={() => onRequestFriend(user)}
                           >
                              친구 요청
                           </button>
                        )}
                     </div>
                  )
                )}
            </div>
         </div>
      </div>
   );
};

export default ProfileDetailModal;
