import PlanTextField from './PlanTextField';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useScheduleStore } from '../../store/scheduleStore';
import { useUserStore } from '../../store/userStore';
import { useChatStore } from '../../store/chatStore';
import { getScheduleDetail, getProjectMembers } from '../../apis/scheduleApi';
import './PlanCreateModal.css';
import './PlanDetailModal.css';

const PlanDetailModal = ({
   isOpen = false,
   plan = null,
   onClose = () => {},
   onEdit = () => {},
   onDelete = () => {},
   participants = [], // 프로젝트(채널) 참여자 목록
   projectName,
}) => {
   const navigate = useNavigate();
   const [detailData, setDetailData] = useState(null);
   const [loading, setLoading] = useState(false);
   const [editing, setEditing] = useState(false);
   // local edit states
   const [nameS, setNameS] = useState('');
   const [startDateS, setStartDateS] = useState('');
   const [startTimeS, setStartTimeS] = useState('');
   const [endDateS, setEndDateS] = useState('');
   const [endTimeS, setEndTimeS] = useState('');
   const [allDayS, setAllDayS] = useState(false);
   const [descriptionS, setDescriptionS] = useState('');
   const [colorS, setColorS] = useState('#de6969');
   const [attendeesS, setAttendeesS] = useState([]);
   const [fetchedParticipants, setFetchedParticipants] = useState([]);
   const [loadingParticipants, setLoadingParticipants] = useState(false);
   const updateScheduleRemote = useScheduleStore(s => s.updateScheduleRemote);

   // 일정 상세 정보 조회
   useEffect(() => {
      if (!isOpen || !plan) {
         setDetailData(null);
         setEditing(false);
         return;
      }

      const scheduleId = plan.schedule_id || plan.id;
      if (!scheduleId) {
         setDetailData(plan);
         return;
      }

      const fetchDetail = async () => {
         setLoading(true);
         try {
            const data = await getScheduleDetail(scheduleId);
            setDetailData(data);
         } catch (e) {
            console.debug('getScheduleDetail failed', e);
            setDetailData(plan); // 실패 시 기존 데이터 사용
         } finally {
            setLoading(false);
         }
      };

      fetchDetail();
   }, [isOpen, plan]);

   // sync local edit buffer when data loads or edit mode exits
   useEffect(() => {
      if (!detailData && !plan) return;
      const data = detailData || plan;
      const { name, start_date, end_date, description, attendees, color } = data;
      const fmtDate = ds => {
         if (!ds) return '';
         try {
            const d = new Date(ds);
            const y = d.getFullYear();
            const m = String(d.getMonth() + 1).padStart(2, '0');
            const dd = String(d.getDate()).padStart(2, '0');
            return `${y}-${m}-${dd}`;
         } catch {
            return '';
         }
      };
      const fmtTime = ds => {
         if (!ds) return '';
         try {
            const d = new Date(ds);
            const h = String(d.getHours()).padStart(2, '0');
            const mm = String(d.getMinutes()).padStart(2, '0');
            return `${h}:${mm}`;
         } catch {
            return '';
         }
      };
      const s = fmtDate(start_date);
      const e = fmtDate(end_date);
      const st = fmtTime(start_date);
      const et = fmtTime(end_date);
      const same = s && e && s === e;
      const all = same && st === '00:00' && (et === '23:59' || et === '00:00');
      setNameS(name || '');
      setStartDateS(s);
      setStartTimeS(st);
      setEndDateS(e);
      setEndTimeS(et);
      setAllDayS(!!all);
      setDescriptionS(description || '');
      setColorS(color || '#de6969');
      // 개인 일정(project_id == null)에서는 항상 본인만 담당자
      const uidNum = Number(data.user_id);
      if (data.project_id == null) {
         setAttendeesS(Number.isFinite(uidNum) ? [uidNum] : []);
      } else {
         setAttendeesS(Array.isArray(attendees) ? attendees.map(a => a.user_id) : []);
      }
   }, [detailData, plan]);

   if (!isOpen || !plan) return null;

   // API 데이터가 있으면 사용, 없으면 기존 plan 데이터 사용
   const currentData = detailData || plan;
   const { name, start_date, end_date, description, attendees, project_id } = currentData;

   // 날짜 포맷 변환 (YYYY-MM-DD)
   const formatDate = dateString => {
      if (!dateString) return '';
      try {
         const date = new Date(dateString);
         const y = date.getFullYear();
         const m = String(date.getMonth() + 1).padStart(2, '0');
         const d = String(date.getDate()).padStart(2, '0');
         return `${y}-${m}-${d}`;
      } catch {
         return '';
      }
   };

   // 시간 포맷 변환 (HH:MM)
   const formatTimeHHMM = dateString => {
      if (!dateString) return '';
      try {
         const date = new Date(dateString);
         const h = String(date.getHours()).padStart(2, '0');
         const m = String(date.getMinutes()).padStart(2, '0');
         return `${h}:${m}`;
      } catch {
         return '';
      }
   };

   const start = formatDate(start_date);
   const end = formatDate(end_date);
   const startTime = formatTimeHHMM(start_date);
   const endTime = formatTimeHHMM(end_date);
   const sameDay = start && end && start === end;
   const isAllDay = sameDay && startTime === '00:00' && (endTime === '23:59' || endTime === '00:00');
   const color = currentData.color || '#de6969';
   const label = t => <div className="plan-detail__label">{t}</div>;
   // Try to resolve project name from chat store as well
   const chatName = useChatStore(s => {
      const pid = (detailData || plan)?.project_id;
      if (!pid) return undefined;
      const chat = s.chats?.find?.(c => Number(c.id) === Number(pid));
      return chat?.name;
   });

   // Participants source: prefer prop, else fetched by project_id
   const participantOptions =
      Array.isArray(participants) && participants.length > 0 ? participants : fetchedParticipants;
   // Augment: ensure nickname exists by falling back to name when missing
   const participantOptionsAug = (Array.isArray(participantOptions) ? participantOptions : []).map(p => ({
      ...p,
      nickname: p.nickname || p.name || '',
   }));
   // In edit mode, if participants not ready yet, fall back to current attendees mapped to {id,name,profileImage}
   const editAssigneeOptions =
      editing && project_id
         ? Array.isArray(participantOptionsAug) && participantOptionsAug.length > 0
            ? participantOptionsAug
            : Array.isArray(attendees)
              ? attendees
                   .map(a => ({
                      id: Number(a.user_id),
                      nickname: a.nickname || a.name || '',
                      profileImage: a.profile_image || '',
                   }))
                   .filter(u => Number.isFinite(u.id))
              : []
         : [];

   const makeTwoCols = (a = []) => [a.slice(0, 5), a.slice(5, 10)];
   const displayNickname = u => u?.nickname || '';
   const [editCol1, editCol2] = makeTwoCols(editAssigneeOptions);
   // Personal schedule fallback attendee from current user store (latest nickname)
   const me = useUserStore(s => s.me);
   const myId = Number(me?.user_id || me?.user?.user_id);
   const myName = me?.nickname || me?.name || me?.user?.nickname || me?.user?.name || '';
   const myAvatar = me?.profile_image || me?.user?.profile_image || '';
   const myNickname = myName; // alias to avoid undefined when referenced elsewhere
   const personalAttendees =
      project_id == null
         ? [
              {
                 user_id: myId,
                 name: myName,
                 nickname: myName,
                 profile_image: myAvatar,
              },
           ]
         : [];
   // Enrich project attendees with latest nickname/profile from participantOptions for view mode
   const participantMap = new Map(
      (Array.isArray(participantOptionsAug) ? participantOptionsAug : []).map(p => [
         Number(p.id),
         { nickname: p.nickname || p.name || '', name: p.name || '', profileImage: p.profileImage || '' },
      ]),
   );
   const enrichedAttendees =
      project_id != null && Array.isArray(attendees)
         ? attendees.map(u => {
              const pid = Number(u.user_id);
              const pm = participantMap.get(pid);
              return pm
                 ? {
                      ...u,
                      nickname: u.nickname || pm.nickname || '',
                      profile_image: u.profile_image || pm.profileImage || '',
                   }
                 : u;
           })
         : attendees;
   const viewSource =
      project_id == null ? personalAttendees : Array.isArray(enrichedAttendees) ? enrichedAttendees : [];
   const [viewCol1, viewCol2] = makeTwoCols(viewSource);

   // Fetch project participants on open if project schedule and none provided via props
   useEffect(() => {
      if (!isOpen) return;
      const pid = (detailData || plan)?.project_id;
      if (!pid) {
         setFetchedParticipants([]);
         return;
      }
      if (Array.isArray(participants) && participants.length > 0) return;
      let cancelled = false;
      (async () => {
         try {
            setLoadingParticipants(true);
            const res = await getProjectMembers(pid);
            const members = Array.isArray(res?.project_members) ? res.project_members : [];
            const mapped = members
               .map(m => {
                  const u = m?.user || {};
                  const id = Number(u.user_id);
                  return {
                     id: id,
                     nickname: u.nickname || '',
                     profileImage: u.profile_image || '',
                  };
               })
               .filter(u => Number.isFinite(u.id));
            if (!cancelled) setFetchedParticipants(mapped);
         } catch (e) {
            if (!cancelled) setFetchedParticipants([]);
         } finally {
            if (!cancelled) setLoadingParticipants(false);
         }
      })();
      return () => {
         cancelled = true;
      };
   }, [isOpen, detailData, plan, participants]);

   // Build ISO string from date+time like create/edit modals do
   const toIso = (d, t) => {
      const dateStr = d || '';
      const timeStr = t ? `${t}:00` : '00:00:00';
      return `${dateStr}T${timeStr}.000Z`;
   };

   // Validation (edit mode): prevent end earlier than start, same as create modal
   const startDT_edit = editing && startDateS ? new Date(`${startDateS}T${startTimeS || '00:00'}:00`) : null;
   const endDT_edit = editing && endDateS ? new Date(`${endDateS}T${endTimeS || '00:00'}:00`) : null;
   const invalidRange = editing && startDT_edit && endDT_edit ? endDT_edit.getTime() < startDT_edit.getTime() : false;

   const saveEdit = async () => {
      // originals derived from current data (for no-op and defaults)
      const origSD = start;
      const origED = end;
      const origST = startTime;
      const origET = endTime;
      const origAll = isAllDay;

      // effective values to submit: prefer edited state, else keep originals
      const sD = allDayS ? startDateS || endDateS || origSD || origED : startDateS || origSD;
      const eD = allDayS ? startDateS || endDateS || origSD || origED : endDateS || origED;
      const sT = allDayS ? '00:00' : startTimeS || origST || '00:00';
      let eT;
      if (allDayS) {
         // preserve original representation (00:00 vs 23:59) if it was all-day
         if (origAll && (origET === '00:00' || origET === '23:59')) {
            eT = origET;
         } else {
            eT = '23:59';
         }
      } else {
         eT = endTimeS || origET || sT;
      }
      // simple validation
      if (!sD || !eD) {
         alert('날짜를 확인해 주세요.');
         return;
      }
      const startDT = new Date(`${sD}T${sT || '00:00'}:00`).getTime();
      const endDT = new Date(`${eD}T${eT || '00:00'}:00`).getTime();
      if (endDT < startDT) {
         alert('끝 날짜/시간이 시작보다 빠를 수 없습니다.');
         return;
      }
      try {
         const backendId = (detailData || plan)?.schedule_id ?? (detailData || plan)?.id_backend;
         if (backendId == null) throw new Error('식별자를 찾을 수 없습니다.');
         const userId = (detailData || plan)?.user_id;
         if (!Number.isInteger(Number(userId))) {
            alert('사용자 정보를 확인할 수 없습니다.');
            return;
         }
         const nextName = (nameS?.trim() ?? '') || name || '일정';
         const nextDesc = descriptionS ?? (description || '');
         const nextColor = colorS || color || '#de6969';
         const existingPid = (detailData || plan)?.project_id;
         const origAttendeeIds =
            existingPid != null
               ? Array.isArray((detailData || plan)?.attendees)
                  ? (detailData || plan).attendees.map(a => a.user_id)
                  : []
               : [Number(userId)];
         const nextAttendees =
            existingPid != null ? (Array.isArray(attendeesS) ? attendeesS : origAttendeeIds) : [Number(userId)];

         // no-op guard: if nothing changed, just exit edit mode without API call
         const arraysEqual = (a = [], b = []) => {
            if (a.length !== b.length) return false;
            const sa = [...a].sort();
            const sb = [...b].sort();
            for (let i = 0; i < sa.length; i++) if (sa[i] !== sb[i]) return false;
            return true;
         };
         const noChange =
            nextName === (name || '일정') &&
            nextDesc === (description || '') &&
            nextColor === (color || '#de6969') &&
            sD === (origSD || '') &&
            eD === (origED || '') &&
            sT === (origST || '') &&
            eT === (origET || '') &&
            arraysEqual(nextAttendees, origAttendeeIds);
         if (noChange) {
            setEditing(false);
            return;
         }

         const unchangedDateTime =
            sD === (origSD || '') && eD === (origED || '') && sT === (origST || '') && eT === (origET || '');
         const origStartISO = (detailData || plan)?.start_date;
         const origEndISO = (detailData || plan)?.end_date;
         const req = {
            name: nextName,
            description: nextDesc,
            start_date: unchangedDateTime && origStartISO ? origStartISO : toIso(sD, sT),
            end_date: unchangedDateTime && origEndISO ? origEndISO : toIso(eD, eT),
            color: nextColor,
            user_id: Number(userId),
            attendees: nextAttendees,
         };
         if (existingPid != null) req.project_id = existingPid;
         await updateScheduleRemote(backendId, req, (detailData || plan)?.id);
         // reflect locally and exit edit mode
         // rebuild attendees objects preserving known info and enriching from participant sources
         const prevAttObjs = Array.isArray((detailData || plan)?.attendees) ? (detailData || plan).attendees : [];
         const byId = new Map(prevAttObjs.map(u => [Number(u.user_id), u]));
         // Build lookup from participant sources (props or fetched) used in edit
         const srcPeople =
            Array.isArray(participants) && participants.length > 0
               ? participants.map(p => ({
                    user_id: Number(p.id),
                    nickname: p.nickname || '',
                    profile_image: p.profileImage || '',
                 }))
               : fetchedParticipants.map(p => ({
                    user_id: Number(p.id),
                    nickname: p.nickname || '',
                    profile_image: p.profileImage || '',
                 }));
         const peopleMap = new Map(srcPeople.filter(p => Number.isFinite(p.user_id)).map(p => [p.user_id, p]));
         const nextAttObjs =
            existingPid != null
               ? nextAttendees.map(id => byId.get(Number(id)) || peopleMap.get(Number(id)) || { user_id: Number(id) })
               : [
                    {
                       user_id: Number(userId),
                       nickname: myNickname,
                       profile_image: myAvatar,
                    },
                 ];
         setDetailData({ ...(detailData || plan), ...req, project_id: existingPid, attendees: nextAttObjs });
         setEditing(false);
      } catch (e) {
         alert(e?.message || '일정 수정 실패');
      }
   };

   if (loading) {
      return (
         <div className="plan-create__overlay" onClick={onClose}>
            <div className="plan-create__modal" onClick={e => e.stopPropagation()}>
               <div className="plan-create__header" style={{ position: 'relative', paddingRight: 28 }}>
                  <div className="plan-create__title">일정 정보를 불러오는 중...</div>
               </div>
            </div>
         </div>
      );
   }

   return (
      <div className="plan-create__overlay" onClick={onClose}>
         <div className="plan-create__modal plan-detail" onClick={e => e.stopPropagation()}>
            <div className="plan-create__header">
               <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <div
                     className="plan-create__title"
                     title={
                        project_id
                           ? chatName || projectName || `프로젝트 #${(detailData || plan)?.project_id}`
                           : '내 일정'
                     }>
                     {project_id
                        ? `채널 '${chatName || projectName || `프로젝트 #${(detailData || plan)?.project_id}`}'의 일정`
                        : '내 일정'}
                  </div>
                  {project_id && (
                     <button
                        className="plan-detail__to-channel"
                        type="button"
                        onClick={() => navigate(`/chat/${(detailData || plan)?.project_id}`)}
                        style={{
                           marginLeft: 0,
                           border: '0.0625rem solid #e5e7eb',
                           background: '#fff',
                           borderRadius: 6,
                           padding: '0.125rem 0.375rem',
                           fontSize: 11,
                           cursor: 'pointer',
                           color: '#374151',
                        }}>
                        채널로 이동
                     </button>
                  )}
               </div>
               <button
                  className="plan-create__close"
                  onClick={onClose}
                  aria-label="close"
                  style={{ position: 'absolute', top: 15, right: 20, lineHeight: 1 }}>
                  ×
               </button>
            </div>

            <div className="plan-detail__content">
               <div className={editing ? undefined : 'plan-detail__lock'}>
                  {/* 제목 + 색상: 생성 모달과 동일 레이아웃 */}
                  <div className="plan-create__row">
                     <input
                        className="plan-create__input plan-create__input--title"
                        placeholder="일정 내용을 입력하세요."
                        value={editing ? nameS : name || ''}
                        onChange={editing ? e => setNameS(e.target.value) : undefined}
                        readOnly={!editing}
                     />
                     <label className="plan-create__color">
                        <input
                           type="color"
                           value={editing ? colorS : color}
                           onChange={editing ? e => setColorS(e.target.value) : undefined}
                           aria-label="color"
                        />
                        <span style={{ background: editing ? colorS : color }} />
                     </label>
                  </div>

                  {/* 시작 */}
                  <div className="plan-create__group">
                     <div className="plan-create__label">시작</div>
                     <div className="plan-create__controls plan-detail__controls">
                        <input
                           type="date"
                           className="plan-create__input"
                           value={editing ? startDateS : start || ''}
                           onChange={editing ? e => setStartDateS(e.target.value) : undefined}
                        />
                        <input
                           type="time"
                           className="plan-create__input"
                           value={editing ? startTimeS : startTime || ''}
                           onChange={editing ? e => setStartTimeS(e.target.value) : undefined}
                           placeholder="시간"
                           disabled={editing ? allDayS : false}
                        />
                     </div>
                  </div>

                  {/* 종일 */}
                  <div className="plan-create__group">
                     <div className="plan-create__label">종일</div>
                     <div className="plan-create__controls">
                        <label className="allday-label">
                           <input
                              type="checkbox"
                              checked={editing ? allDayS : !!isAllDay}
                              onChange={editing ? e => setAllDayS(e.target.checked) : undefined}
                           />
                           <span className="allday-text">하루종일</span>
                        </label>
                     </div>
                  </div>

                  {/* 끝 */}
                  <div className="plan-create__group">
                     <div className="plan-create__label">끝</div>
                     <div className="plan-create__controls plan-detail__controls">
                        <input
                           type="date"
                           className="plan-create__input"
                           value={editing ? endDateS : end || ''}
                           onChange={editing ? e => setEndDateS(e.target.value) : undefined}
                           min={editing ? startDateS || undefined : undefined}
                           aria-invalid={invalidRange ? 'true' : undefined}
                        />
                        <input
                           type="time"
                           className="plan-create__input"
                           value={editing ? endTimeS : endTime || ''}
                           onChange={editing ? e => setEndTimeS(e.target.value) : undefined}
                           placeholder="시간"
                           min={editing && startDateS && endDateS === startDateS ? startTimeS || undefined : undefined}
                           disabled={editing ? allDayS : false}
                           aria-invalid={invalidRange ? 'true' : undefined}
                        />
                     </div>
                     {editing && invalidRange && (
                        <div className="plan-create__error">끝 날짜/시간이 시작보다 빠를 수 없습니다.</div>
                     )}
                  </div>

                  <div className="plan-create__group">
                     <div className="plan-create__label">메모</div>
                     <PlanTextField
                        value={editing ? descriptionS : description || ''}
                        onChange={editing ? e => setDescriptionS(e.target.value) : undefined}
                        rows={4}
                     />
                  </div>

                  {editing && project_id ? (
                     <div className="plan-create__group">
                        <div className="plan-create__label">담당자</div>
                        <div
                           className="plan-create__controls"
                           style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                           {loadingParticipants && participantOptions.length === 0 && (
                              <div className="plan-create__hint" style={{ color: '#6b7280', fontSize: 12 }}>
                                 방 참여자 목록을 불러오는 중...
                              </div>
                           )}
                           <div
                              style={{ display: 'flex', flexDirection: 'column', gap: 6, flex: '1 1 0', minWidth: 0 }}>
                              {editCol1.map(u => (
                                 <label key={u.id} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                    <input
                                       type="checkbox"
                                       checked={attendeesS.includes(u.id)}
                                       onChange={() =>
                                          setAttendeesS(prev =>
                                             prev.includes(u.id) ? prev.filter(id => id !== u.id) : [...prev, u.id],
                                          )
                                       }
                                    />
                                    {u.profileImage ? (
                                       <img
                                          src={u.profileImage}
                                          alt={u.name}
                                          style={{ width: 24, height: 24, borderRadius: '50%', objectFit: 'cover' }}
                                       />
                                    ) : (
                                       <div
                                          style={{
                                             width: 24,
                                             height: 24,
                                             borderRadius: '50%',
                                             backgroundColor: '#e5e7eb',
                                             display: 'flex',
                                             alignItems: 'center',
                                             justifyContent: 'center',
                                             fontSize: 12,
                                             color: '#6b7280',
                                          }}>
                                          {u.nickname?.charAt(0) || 'U'}
                                       </div>
                                    )}
                                    <span className="plan-assignee-name">{u.nickname}</span>
                                 </label>
                              ))}
                           </div>
                           {editCol2.length > 0 && (
                              <div
                                 style={{
                                    display: 'flex',
                                    flexDirection: 'column',
                                    gap: 6,
                                    flex: '1 1 0',
                                    minWidth: 0,
                                 }}>
                                 {editCol2.map(u => (
                                    <label key={u.id} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                       <input
                                          type="checkbox"
                                          checked={attendeesS.includes(u.id)}
                                          onChange={() =>
                                             setAttendeesS(prev =>
                                                prev.includes(u.id) ? prev.filter(id => id !== u.id) : [...prev, u.id],
                                             )
                                          }
                                       />
                                       {u.profileImage ? (
                                          <img
                                             src={u.profileImage}
                                             alt={u.name}
                                             style={{ width: 24, height: 24, borderRadius: '50%', objectFit: 'cover' }}
                                          />
                                       ) : (
                                          <div
                                             style={{
                                                width: 24,
                                                height: 24,
                                                borderRadius: '50%',
                                                backgroundColor: '#e5e7eb',
                                                display: 'flex',
                                                alignItems: 'center',
                                                justifyContent: 'center',
                                                fontSize: 12,
                                                color: '#6b7280',
                                             }}>
                                             {u.nickname?.charAt(0) || 'U'}
                                          </div>
                                       )}
                                       <span className="plan-assignee-name">{u.nickname}</span>
                                    </label>
                                 ))}
                              </div>
                           )}
                        </div>
                     </div>
                  ) : (
                     project_id != null &&
                     Array.isArray(attendees) &&
                     attendees.length > 0 && (
                        <div className="plan-create__group">
                           <div className="plan-create__label">담당자</div>
                           <div
                              className="plan-create__controls"
                              style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                              <div
                                 style={{
                                    display: 'flex',
                                    flexDirection: 'column',
                                    gap: 6,
                                    flex: '1 1 0',
                                    minWidth: 0,
                                 }}>
                                 {viewCol1.map(u => (
                                    <label key={u.user_id} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                       {editing && project_id != null && (
                                          <input
                                             type="checkbox"
                                             checked={attendeesS.includes(u.user_id)}
                                             onChange={() =>
                                                setAttendeesS(prev =>
                                                   prev.includes(u.user_id)
                                                      ? prev.filter(id => id !== u.user_id)
                                                      : [...prev, u.user_id],
                                                )
                                             }
                                          />
                                       )}
                                       {(project_id == null ? me?.profile_image : u.profile_image) ? (
                                          <img
                                             src={project_id == null ? me?.profile_image || '' : u.profile_image || ''}
                                             alt={
                                                project_id == null
                                                   ? me?.nickname || me?.name || 'me'
                                                   : u.name || u.nickname || 'user'
                                             }
                                             style={{ width: 24, height: 24, borderRadius: '50%', objectFit: 'cover' }}
                                          />
                                       ) : (
                                          <div
                                             style={{
                                                width: 24,
                                                height: 24,
                                                borderRadius: '50%',
                                                backgroundColor: '#e5e7eb',
                                                display: 'flex',
                                                alignItems: 'center',
                                                justifyContent: 'center',
                                                fontSize: 12,
                                                color: '#6b7280',
                                             }}>
                                             {(project_id == null
                                                ? me?.nickname || me?.name || ''
                                                : u.name || u.nickname || 'U'
                                             )?.charAt(0) || 'U'}
                                          </div>
                                       )}
                                       <span className="plan-assignee-name">
                                          {project_id == null
                                             ? me?.nickname || me?.name || u.name || u.nickname || '나'
                                             : u.nickname || u.name || '알 수 없음'}
                                       </span>
                                    </label>
                                 ))}
                              </div>
                              {viewCol2.length > 0 && (
                                 <div
                                    style={{
                                       display: 'flex',
                                       flexDirection: 'column',
                                       gap: 6,
                                       flex: '1 1 0',
                                       minWidth: 0,
                                    }}>
                                    {viewCol2.map(u => (
                                       <label key={u.user_id} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                          {editing && project_id != null && (
                                             <input
                                                type="checkbox"
                                                checked={attendeesS.includes(u.user_id)}
                                                onChange={() =>
                                                   setAttendeesS(prev =>
                                                      prev.includes(u.user_id)
                                                         ? prev.filter(id => id !== u.user_id)
                                                         : [...prev, u.user_id],
                                                   )
                                                }
                                             />
                                          )}
                                          {(project_id == null ? me?.profile_image : u.profile_image) ? (
                                             <img
                                                src={
                                                   project_id == null ? me?.profile_image || '' : u.profile_image || ''
                                                }
                                                alt={
                                                   project_id == null
                                                      ? me?.nickname || me?.name || 'me'
                                                      : u.name || u.nickname || 'user'
                                                }
                                                style={{
                                                   width: 24,
                                                   height: 24,
                                                   borderRadius: '50%',
                                                   objectFit: 'cover',
                                                }}
                                             />
                                          ) : (
                                             <div
                                                style={{
                                                   width: 24,
                                                   height: 24,
                                                   borderRadius: '50%',
                                                   backgroundColor: '#e5e7eb',
                                                   display: 'flex',
                                                   alignItems: 'center',
                                                   justifyContent: 'center',
                                                   fontSize: 12,
                                                   color: '#6b7280',
                                                }}>
                                                {(project_id == null
                                                   ? me?.nickname || me?.name || ''
                                                   : u.name || u.nickname || 'U'
                                                )?.charAt(0) || 'U'}
                                             </div>
                                          )}
                                          <span className="plan-assignee-name">
                                             {project_id == null
                                                ? me?.nickname || me?.name || u.name || u.nickname || '나'
                                                : u.nickname || u.name || '알 수 없음'}
                                          </span>
                                       </label>
                                    ))}
                                 </div>
                              )}
                           </div>
                        </div>
                     )
                  )}
               </div>
            </div>

            <div className="plan-detail__actions">
               <button
                  className={`plan-create__submit ${editing ? 'plan-detail__primary' : ''}`}
                  type="button"
                  onClick={() => (editing ? saveEdit() : setEditing(true))}
                  disabled={editing ? invalidRange : false}>
                  {editing ? '수정 완료' : '수정하기'}
               </button>
               <button className="plan-create__submit plan-detail__delete" type="button" onClick={onDelete}>
                  삭제하기
               </button>
            </div>
         </div>
      </div>
   );
};

export default PlanDetailModal;
