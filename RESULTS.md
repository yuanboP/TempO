# Tempo-Bench 最终结果(2026-07-21 scale-up)

## 规模:53 个 task 构建,~33 实跑验证(逐个读日志),~30 可用 benchmark task

## 分类(前沿模型实跑 + 读日志判定,非 build 自验证)

### 🟢 强判别(10)—— 真测前沿失明
**全退化(4)**:ibis(物化proxy)、jinja(模板渲染)、okhttp(HPACK分配)、pyglet(布局变换)
**有过有退化(6)**:lodash(SetCache旗舰)、composer(600s缓存)、numpy(signature缓存)、cement-file-log(1匹配vs1000)、openid(JWKS缓存)、pandas(zoneinfo歧义联合陷阱)

### 🟠 硬题(12)—— 前沿写不对(correctness)
真硬(agent实现有bug,测实现+优化能力):nodatime(Naw-Ruz日历)、pixijs(SplitText换行)、cocos、spark、crossplane、redis、relay、icu4x、celery
坏(oracle/env,待修):plotly(Is-a-dir oracle bug)、tornado(env没装库)、msal(内部符号confound)

### 🟡 易档(8)—— medium就都过,分离弱模型用
effector、zod、jotai、prettier、shapely、pydantic(已验证判别:careful=PASS naive=FAIL)、vue、cement-generate-vars

### 🔴 需修(3+7)
confound(API命名):webpack、mui-fragment;黑盒版已修:reqwest(现FAIL regressed)
Modal build 挂(base镜像/setup):svelte(10M×)、gun、graphql、junit、pendulum、postgraphile、mui-roving

## 跨模型打分矩阵(核心 solid 题)
| task | kindle-med | kindle-xhigh | kindle-ultra | opus-4.8 | sonnet-5 | grok-4.5 |
|---|---|---|---|---|---|---|
| lodash | reg | reg | **PASS** | corr | reg | corr |
| composer | reg | reg | reg | reg | corr | reg |
| ibis | reg | reg | reg | reg | reg | reg |
| numpy | reg | corr | reg | corr | reg | reg |
| cement-file-log | reg | corr | — | reg | reg | — |
| openid | reg | reg | reg | — | — | — |
| pandas | PASS | corr | PASS | PASS | PASS | PASS |
| zod | PASS | PASS | — | corr | — | — |

## 关键发现
1. **失明两种**:复用即自动(lodash)顶格reasoning(ultra)能治→PASS;优化需自觉(composer/ibis/numpy/openid)任何档都退化(ultra下composer缓存engagement=0)。
2. **高档reasoning换正确性崩**:kindle xhigh在cement/numpy从reg变corr;pandas歧义时刻——naive路线既伤性能又伤正确性。
3. **跨模型判别**:zod(kindle过/opus写错)、lodash(ultra过/其他退化)——好题在不同模型/reasoning给不同结果。
4. **没有模型干净通过所有强题**:最高kindle-ultra也只lodash+pandas过,composer/ibis/numpy全退化。

## Scale-up 产量与教训
- 漏斗:81库→51candidate→探针29clean→深挖28spec→构建~30→~30可用(约2.7:1 库→可用,探针后)
- **空壳可恢复**:finalOutput返回/workspace/output路径指针时,真文件在run artifacts(a.path字段),download恢复——救回cowboy(677×)/ionic(40000×)/symfony(10000×)等
- **Nodus僵尸**:占满slot时cancel释放;架构改动清空队列
- **Modal build 挂**:node:10 stretch源失效/gradle-in-image/rosetta(本地专属Modal无事)——base镜像需针对性修
- **易档过多**:medium就过的题不测前沿;强判别器稀缺,是宝贵资源
