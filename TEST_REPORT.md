# تقرير الاختبارات (PRODUCTION)

التاريخ: 2026-12-23. اختبارات pytest الآلية: 33 ناجح، 0 فاشل.

| الاختبار | النتيجة | ملاحظة |
|---|---|---|
| 1 بنية المجلدات | نجح | test_structure_and_assets |
| 2 ملفات Python | نجح | ترجمة كل الملفات |
| 3 استيراد المكتبات | نجح | test_all_python_compiles_and_imports |
| 4 الإعدادات | نجح | test_settings_validation |
| 5 قاعدة البيانات | نجح | ضمن اختبار الإنتاج الكامل |
| 6 توليد الأفكار | نجح | 400 تحدٍّ لكل نوع |
| 7 منع التكرار | نجح | test_duplicates_are_never_reused |
| 8 السيناريو | نجح | قصير وطويل |
| 9 التحقق من الإجابات | نجح | يشمل رفض إجابات خاطئة. بنك الأسئلة نفسه لم يراجعه طرف ثانٍ |
| 10 Edge-TTS | **لم يُختبر** | خادم الخدمة محجوب في بيئة البناء. اختُبر فقط الانتقال إلى eSpeak NG |
| 11 الموارد الصوتية | نجح | توليد الملفات الـ18 وفك ترميزها. الخطوط نُزّلت من google/fonts |
| 12 دمج الموسيقى والمؤثرات | نجح | فحص مستوى الصوت آلياً. لم يُقيَّم بالأذن |
| 13 المشاهد | نجح | إنتاج فعلي وفحص إطارات بصرياً |
| 14 FFmpeg | نجح | الإصدار 6.1 |
| 15 فيديو فعلي | نجح | 5 قصيرة 1080×1920، وطويل واحد 1920×1080 بخمسة أسئلة (133 ثانية)، بصوت eSpeak |
| 16 سلامة الفيديو | نجح | ffprobe وفك ترميز كامل |
| 17 الصورة المصغرة | نجح | الحجم، وفحص بصري للأفقية |
| 18 GitHub Actions | **جزئي** | صحة YAML والصلاحيات فقط. لم يُشغَّل على خوادم GitHub |
| 19 التوقيت المغربي | نجح | يشمل رمضان 2027 (GMT) |
| 20 التشغيل المكرر | نجح | مستودع git محلي: تشغيلان، ورد ضائع، وكاتبان متزامنان |
| 21 فصل النسختين | نجح | test_separation |
| 22 منع النشر في TEST | نجح | لا وحدة نشر ولا استيراد شبكي |
| 23 النشر العام في PRODUCTION | نجح (وهمياً) | بيانات وهمية وجلسة HTTP مزيفة. لم يُرفع أي فيديو حقيقي |

البنود التي تخص النشر وحفظ الحالة (20 و23) شُغّلت في نسخة PRODUCTION، والبندان 21 و22 في TEST.

## مخرجات pytest
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /usr/bin/python3
rootdir: /home/claude/dist/SHAM3A_AI_PRODUCTION
plugins: platformdirs-4.13.0
collecting ... collected 33 items

tests/test_content.py::test_hundreds_of_challenges_validate[numbers] PASSED [  3%]
tests/test_content.py::test_hundreds_of_challenges_validate[riddle] PASSED [  6%]
tests/test_content.py::test_hundreds_of_challenges_validate[quiz] PASSED [  9%]
tests/test_content.py::test_hundreds_of_challenges_validate[odd_one] PASSED [ 12%]
tests/test_content.py::test_hundreds_of_challenges_validate[cipher] PASSED [ 15%]
tests/test_content.py::test_wrong_answer_is_rejected[numbers] PASSED     [ 18%]
tests/test_content.py::test_wrong_answer_is_rejected[cipher] PASSED      [ 21%]
tests/test_content.py::test_wrong_answer_is_rejected[quiz] PASSED        [ 24%]
tests/test_content.py::test_bank_answers_are_unambiguous PASSED          [ 27%]
tests/test_content.py::test_duplicates_are_never_reused PASSED           [ 30%]
tests/test_content.py::test_exhausted_bank_falls_back PASSED             [ 33%]
tests/test_content.py::test_script_and_metadata[short] PASSED            [ 36%]
tests/test_content.py::test_script_and_metadata[long] PASSED             [ 39%]
tests/test_media.py::test_all_sounds_decode PASSED                       [ 42%]
tests/test_media.py::test_synth_rebuilds_missing PASSED                  [ 45%]
tests/test_media.py::test_tts_falls_back_to_offline_voice PASSED         [ 48%]
tests/test_media.py::test_real_video_is_produced_and_checked PASSED      [ 51%]
tests/test_project.py::test_structure_and_assets PASSED                  [ 54%]
tests/test_project.py::test_all_python_compiles_and_imports PASSED       [ 57%]
tests/test_project.py::test_settings_validation PASSED                   [ 60%]
tests/test_project.py::test_workflows_are_valid_yaml PASSED              [ 63%]
tests/test_project.py::test_morocco_time PASSED                          [ 66%]
tests/test_publishing.py::test_one_video_per_day_across_fresh_runners PASSED [ 69%]
tests/test_publishing.py::test_lost_upload_response_is_reconciled_not_repeated PASSED [ 72%]
tests/test_publishing.py::test_failed_reconcile_keeps_the_upload_flag PASSED [ 75%]
tests/test_publishing.py::test_offline_voice_blocks_publishing PASSED    [ 78%]
tests/test_publishing.py::test_concurrent_writer_is_rejected PASSED      [ 81%]
tests/test_publishing.py::test_unreachable_state_stops_production PASSED [ 84%]
tests/test_youtube.py::test_missing_secrets_named_without_values PASSED  [ 87%]
tests/test_youtube.py::test_expired_refresh_token PASSED                 [ 90%]
tests/test_youtube.py::test_privacy_is_always_public PASSED              [ 93%]
tests/test_youtube.py::test_upload_resumes_and_returns_id PASSED         [ 96%]
tests/test_youtube.py::test_quota_error_is_reported PASSED               [100%]

============================== 33 passed in 5.48s ==============================
```
