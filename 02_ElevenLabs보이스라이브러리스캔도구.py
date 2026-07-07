"""
ElevenLabs 보이스 라이브러리 전수 스캔 도구
세션 기록(139페이지, 13,921개 보이스 스캔 -> Studio Quality 2,092개 필터링)을 바탕으로
재구성한 예시 구현입니다. 실행하려면 ELEVENLABS_API_KEY 환경변수가 필요합니다.
"""

import os
import csv
import time
import requests

API_BASE = "https://api.elevenlabs.io/v2/voices"
API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
PAGE_SIZE = 100


def fetch_all_voices():
    """라이브러리 전체를 페이지네이션으로 끝까지 스캔해 리스트로 반환."""
    voices = []
    next_token = None
    while True:
        params = {"page_size": PAGE_SIZE}
        if next_token:
            params["next_page_token"] = next_token
        resp = requests.get(API_BASE, headers={"xi-api-key": API_KEY}, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        voices.extend(data.get("voices", []))
        next_token = data.get("next_page_token")
        if not data.get("has_more") or not next_token:
            break
        time.sleep(0.2)  # rate limit 여유
    return voices


def dedup_by_voice_id(voices):
    seen = {}
    for v in voices:
        seen[v["voice_id"]] = v  # 동일 voice_id는 마지막 값으로 통일
    return list(seen.values())


def filter_high_quality(voices):
    return [v for v in voices if v.get("category") == "high_quality"]


def search(voices, language=None, keyword=None, gender=None):
    """언어/성별/용도 키워드로 후보를 검색 (예: 일본어 여성 나레이터)."""
    results = []
    for v in voices:
        desc = (v.get("description") or "").lower()
        labels = v.get("labels", {})
        if language and labels.get("language") != language:
            continue
        if gender and (labels.get("gender") or "").lower() != gender.lower():
            continue
        if keyword and keyword.lower() not in desc:
            continue
        results.append(v)
    return results


def save_csv(voices, path="voices_high_quality.csv"):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["voice_id", "name", "category", "language", "description"])
        for v in voices:
            writer.writerow([
                v.get("voice_id"),
                v.get("name"),
                v.get("category"),
                v.get("labels", {}).get("language"),
                v.get("description"),
            ])


if __name__ == "__main__":
    all_voices = fetch_all_voices()
    unique_voices = dedup_by_voice_id(all_voices)
    hq_voices = filter_high_quality(unique_voices)

    print(f"전체 보이스: {len(unique_voices)}개 / Studio Quality: {len(hq_voices)}개")
    save_csv(hq_voices)

    # 활용 예시: 일본어 나레이션 특화 여성 보이스 검색
    ja_narrators = search(hq_voices, language="ja", gender="female", keyword="narration")
    print(f"일본어 나레이터 후보: {len(ja_narrators)}개")
