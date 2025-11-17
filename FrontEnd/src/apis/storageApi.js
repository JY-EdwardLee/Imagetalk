// 보관함 관련 API
import api from './Baseapi.js';
import { buildImageUrl, isDataUrl } from '../utils/chatUtils.js';

// 미디어 베이스 URL
const MEDIA_BASE = import.meta.env.VITE_MEDIA_BASE_URL;

// 사용자 전체 미디어 파일 조회
export async function getUserMedias(userId) {
   const uid = Number(userId);
   if (!Number.isFinite(uid)) throw new Error('getUserMedias requires valid user id');

   try {
      const response = await api.get(`/query/users/${uid}/medias`);
      return response.data;
   } catch (error) {
      console.error('사용자 미디어 조회 API 오류:', error);
      throw error;
   }
}

// 사용자 북마크 조회
export async function getUserBookmarks(userId) {
   const uid = Number(userId);
   if (!Number.isFinite(uid)) throw new Error('getUserBookmarks requires valid user id');

   try {
      const response = await api.get(`/query/users/${uid}/bookmarks`);
      return response.data;
   } catch (error) {
      console.error('사용자 북마크 조회 API 오류:', error);
      throw error;
   }
}

// 프로젝트별 미디어 파일 조회
export async function getProjectMedias(projectId) {
   const pid = Number(projectId);
   if (!Number.isFinite(pid)) throw new Error('getProjectMedias requires valid project id');

   try {
      const response = await api.get(`/query/projects/${pid}/medias`);
      return response.data;
   } catch (error) {
      console.error('프로젝트 미디어 조회 API 오류:', error);
      throw error;
   }
}

// 백엔드 MediaFile 데이터를 프론트 형식으로 변환
export const mapMediaToStorageItem = (media, bookmarkedMediaIds = new Set()) => {
   // 이미지 URL 생성 로직 개선
   let imageUrl;

   if (isDataUrl(media.file_url)) {
      // data URL인 경우 그대로 사용
      imageUrl = media.file_url;
   } else if (media.file_url.startsWith('/media/')) {
      // 이미 전체 경로인 경우 베이스 URL만 붙여서 완성
      imageUrl = `${MEDIA_BASE.replace(/\/$/, '')}${media.file_url}`;
   } else {
      // 파일명만 있는 경우 buildImageUrl 사용
      imageUrl = buildImageUrl(media.uploader_id, media.file_url, MEDIA_BASE) || media.file_url;
   }

   return {
      id: media.media_id,
      project_id: media.project_id,
      dataUrl: imageUrl, // URL 생성 실패 시 원본 사용
      file_url: media.file_url,
      created_at: media.created_at,
      sender_id: media.uploader_id,
      bookmarked: bookmarkedMediaIds.has(media.media_id),
      canvas_id: media.canvas_id,
      tags: media.tag
         ? media.tag
              .split('#')
              .filter(tag => tag.trim())
              .map(tag => `#${tag.trim()}`)
         : [],
   };
};

// 보관함 데이터 통합 조회 (미디어 + 북마크 정보)
export async function getStorageData(userId) {
   try {
      const [mediasResponse, bookmarksResponse] = await Promise.all([getUserMedias(userId), getUserBookmarks(userId)]);

      // 북마크된 media_id 집합 생성
      const bookmarkedMediaIds = new Set(bookmarksResponse.bookmarks?.map(bookmark => bookmark.media.media_id) || []);

      // 미디어 데이터를 프론트 형식으로 변환
      const storageItems = mediasResponse.medias?.map(media => mapMediaToStorageItem(media, bookmarkedMediaIds)) || [];
      // 중복 제거: file_name과 uploader_id가 같으면 중복으로 간주
      // message_id가 0이 아닌 것을 우선적으로 유지
      const uniqueItems = storageItems.reduce((acc, current) => {
         const duplicateIndex = acc.findIndex(
            item => item.file_url === current.file_url && item.sender_id === current.sender_id,
         );

         if (duplicateIndex === -1) {
            // 중복이 없으면 추가
            acc.push(current);
         } else {
            // 중복이 있으면 message_id가 있는 것을 우선으로 유지
            const existing = acc[duplicateIndex];
            const currentId = parseInt(current.id);
            const existingId = parseInt(existing.id);

            // 현재 아이템이 message_id가 있고(0이 아니고), 기존 아이템은 message_id가 0이면 교체
            if (currentId !== 0 && existingId === 0) {
               acc[duplicateIndex] = current;
            }
            // 둘 다 message_id가 있으면 더 최신 것을 유지 (created_at 비교)
            else if (currentId !== 0 && existingId !== 0) {
               if (new Date(current.created_at) > new Date(existing.created_at)) {
                  acc[duplicateIndex] = current;
               }
            }
         }

         return acc;
      }, []);

      return {
         items: uniqueItems,
         bookmarkedIds: bookmarkedMediaIds,
      };
   } catch (error) {
      console.error('보관함 데이터 조회 오류:', error);
      throw error;
   }
}

// 프로젝트별 보관함 데이터 조회
export async function getProjectStorageData(projectId, userId) {
   try {
      const [projectMediasResponse, bookmarksResponse] = await Promise.all([
         getProjectMedias(projectId),
         getUserBookmarks(userId),
      ]);

      // 북마크된 media_id 집합 생성
      const bookmarkedMediaIds = new Set(bookmarksResponse.bookmarks?.map(bookmark => bookmark.media.media_id) || []);

      // 프로젝트 미디어 데이터를 프론트 형식으로 변환
      const storageItems =
         projectMediasResponse.medias?.map(media => mapMediaToStorageItem(media, bookmarkedMediaIds)) || [];

      // 중복 제거: file_name과 uploader_id가 같으면 중복으로 간주
      // message_id가 0이 아닌 것을 우선적으로 유지
      const uniqueItems = storageItems.reduce((acc, current) => {
         const duplicateIndex = acc.findIndex(
            item => item.file_url === current.file_url && item.sender_id === current.sender_id,
         );

         if (duplicateIndex === -1) {
            // 중복이 없으면 추가
            acc.push(current);
         } else {
            // 중복이 있으면 message_id가 있는 것을 우선으로 유지
            const existing = acc[duplicateIndex];
            const currentId = parseInt(current.id);
            const existingId = parseInt(existing.id);

            // 현재 아이템이 message_id가 있고(0이 아니고), 기존 아이템은 message_id가 0이면 교체
            if (currentId !== 0 && existingId === 0) {
               acc[duplicateIndex] = current;
            }
            // 둘 다 message_id가 있으면 더 최신 것을 유지 (created_at 비교)
            else if (currentId !== 0 && existingId !== 0) {
               if (new Date(current.created_at) > new Date(existing.created_at)) {
                  acc[duplicateIndex] = current;
               }
            }
         }

         return acc;
      }, []);

      return {
         items: uniqueItems,
         bookmarkedIds: bookmarkedMediaIds,
      };
   } catch (error) {
      console.error('프로젝트 보관함 데이터 조회 오류:', error);
      throw error;
   }
}
