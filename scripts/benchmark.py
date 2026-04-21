import os
import json
import sys
import logging
import time
import importlib.util
from config import SERVER_URL, USERNAME, PASSWORD
from api_demo import AdamAPIClient
from Judge_Agent import Judge_Agent
from hard_checker import check_file_existence, headers as checker_headers

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_benchmark(task_dir, llm_model="default"):
    """
    运行基准测试主函数
    1. 读取输入目录
    2. 上传除 prompts.py 之外的所有文件
    3. 从 prompts.py 中读取提示词 (agent_prompt 和 judge_prompt)
    4. 发送提示词给 Agent 和 Judge Agent
    5. 根据 Judge Agent 返回结果和 hard_checker 结果判断任务是否成功
    """
    logger.info(f"开始对目录进行基准测试: {task_dir}")
    
    if not os.path.isdir(task_dir):
        logger.error(f"目录不存在: {task_dir}")
        return False, "Directory not found", "NaN", False, False

    prompts_file = os.path.join(task_dir, "prompts.py")
    if not os.path.exists(prompts_file):
        logger.error(f"在目录中未找到 prompts.py: {task_dir}")
        return False, "prompts.py not found", "NaN", False, False

    # 3. 加载 prompts.py 并获取提示词
    try:
        spec = importlib.util.spec_from_file_location("prompts_module", prompts_file)
        prompts_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(prompts_module)
        
        agent_prompt = getattr(prompts_module, "agent_prompt", None)
        judge_prompt_template = getattr(prompts_module, "judge_prompt", None)
        
        if agent_prompt is None:
            logger.error(f"prompts.py 中未定义 agent_prompt")
            return False, "agent_prompt not defined", "NaN", False, False
            
    except Exception as e:
        logger.error(f"加载 prompts.py 失败: {e}")
        return False, f"Failed to load prompts: {e}", "NaN", False, False

    logger.info(f"读取到 Agent 提示词: {agent_prompt[:100]}...")

    # 2. 准备上传文件 (除 prompts.py 之外的所有文件)
    upload_files = []
    for entry in os.listdir(task_dir):
        full_path = os.path.join(task_dir, entry)
        # 排除 prompts.py 和 prompt.txt (旧文件)
        if os.path.isfile(full_path) and entry != "prompts.py" and entry != "prompt.txt" and not entry.endswith(".pyc"):
            upload_files.append(full_path)
    
    logger.info(f"待上传文件列表: {[os.path.basename(f) for f in upload_files]}")

    # 初始化 API 客户端
    client = AdamAPIClient(SERVER_URL)
    
    task_id = "NaN"
    try:
        # 登录
        logger.info("🔐 登录中...")
        client.login(USERNAME, PASSWORD)

        # 同步 JWT 到 hard_checker 的 headers
        if client.jwt_token:
            checker_headers['Authorization'] = f"Bearer {client.jwt_token}"
            logger.info("✅ 已同步 JWT 到 hard_checker")

        # 上传文件（指数退避重试，最多3次）
        max_retries = 3
        file_ids = []
        for fpath in upload_files:
            file_id = None
            for attempt in range(1, max_retries + 1):
                try:
                    logger.info(f"📁 上传文件中: {os.path.basename(fpath)} (第{attempt}次)")
                    upload_res = client.upload_file(fpath)
                    file_id = upload_res.get('file', {}).get('id')
                    if file_id:
                        file_ids.append(file_id)
                        logger.info(f"✅ 文件上传成功: {os.path.basename(fpath)}, ID: {file_id}")
                    else:
                        logger.error(f"❌ 文件上传返回但缺少文件ID: {fpath}, 响应: {upload_res}")
                    break
                except Exception as e:
                    if attempt < max_retries:
                        wait = 2 ** attempt
                        logger.warning(f"⚠️ 文件上传失败: {os.path.basename(fpath)}, {wait}s 后重试 ({attempt}/{max_retries}), 错误: {e}")
                        time.sleep(wait)
                    else:
                        logger.error(f"❌ 文件上传最终失败: {os.path.basename(fpath)}, 已重试{max_retries}次, 错误: {e}")

        # 4. 将提示词发送给 Agent 服务器
        logger.info(f"🚀 创建 Agent 任务 (模型: {llm_model})...")
        task_res = client.create_agent_task(agent_prompt, file_ids=file_ids, llm_model=llm_model)
        task_id = task_res['taskId']

        # 等待任务完成
        logger.info(f"⏳ 等待任务完成 (ID: {task_id})...")
        final_detail = client.wait_for_task_completion(task_id)
        
        # 获取 Agent 的回答
        messages = final_detail.get('messages', [])
        agent_response = ""
        for msg in reversed(messages):
            if msg.get('role') == 'assistant':
                agent_response = msg.get('content', '')
                break
        
        if not agent_response:
            logger.error("❌ 未获取到 Agent 的回复内容")
            return False, "No agent response", task_id, False, False

        logger.info("✅ Agent 任务已完成，回复内容预览: " + agent_response[:100] + "...")

        # 4. 将提示词发送给 Judge Agent (负责评估任务结果)
        # 如果 prompts.py 中定义了 judge_prompt，则优先使用它
        if judge_prompt_template:
            # 这里的逻辑是：Judge Agent 需要 Agent 的输出作为输入。
            # prompts.py 里的 judge_prompt 已经包含了原始指令，
            # 我们只需要把 Agent 的输出加在前面即可。
            judge_prompt = f"{agent_response}\n\n{judge_prompt_template}"
        else:
            # 回退到默认模板
            judge_prompt = f"以下是 Agent 的任务执行报告：\n\n{agent_response}\n\n原始任务指令：\n{agent_prompt}\n\n请根据以上内容评估任务是否成功。必须以 JSON 格式返回，包含 'success' (布尔值) 和 'generated_files' (字符串列表) 字段。"
        
        logger.info("⚖️ 调用 Judge Agent 进行评估...")
        judge_raw_output = Judge_Agent(judge_prompt)
        logger.info(f"Judge Agent 原始输出: {judge_raw_output}")

        # 5. 解析 Judge Agent 的返回结果
        try:
            # 提取 JSON 部分
            start = judge_raw_output.find('{')
            end = judge_raw_output.rfind('}') + 1
            if start != -1 and end != 0:
                judge_data = json.loads(judge_raw_output[start:end])
            else:
                judge_data = json.loads(judge_raw_output)
        except Exception as e:
            logger.error(f"❌ 解析 Judge Agent 输出失败: {e}")
            return False, f"Failed to parse Judge output: {e}", task_id, False, False

        judge_success = judge_data.get('success')
        # 统一处理 True/False (字符串或布尔)
        if isinstance(judge_success, str):
            judge_success = judge_success.lower() == 'true'
        
        generated_files = judge_data.get('generated_files', [])
        logger.info(f"⚖️ Judge 评估结果: success={judge_success}, generated_files={generated_files}")

        # 5. 判断逻辑
        # (1) Judge Agent 返回的 success 字段必须为 True
        if not judge_success:
            logger.warning("❌ 任务失败: Judge Agent 评估为未成功")
            return False, agent_response, task_id, False, False

        # (2) 如果 Agent 服务器返回了文件，则这些文件必须全部能通过 hard_checker 的检查
        checker_all_passed = True
        if generated_files:
            logger.info("🔧 开始使用 hard_checker 检查生成的文件...")
            for f_path in generated_files:
                # 过滤掉一些非文件路径的描述性文字（如果有的话）
                if not f_path or len(f_path) > 255: continue
                
                logger.info(f"   正在检查文件: {f_path}")
                # 调用 hard_checker
                if not check_file_existence(task_id, f_path):
                    logger.error(f"   ❌ 文件检查未通过: {f_path}")
                    checker_all_passed = False
                else:
                    logger.info(f"   ✅ 文件检查通过: {f_path}")
        else:
            logger.info("ℹ️ Judge Agent 未报告任何生成文件，跳过 hard_checker")

        # 最终判断
        if judge_success and checker_all_passed:
            logger.info("✅ 任务基准测试结果: 【成功】")
            return True, agent_response, task_id, judge_success, checker_all_passed
        else:
            logger.info(f"🚩 任务基准测试结果: 【失败】 (Judge: {judge_success}, Checker: {checker_all_passed})")
            return False, agent_response, task_id, judge_success, checker_all_passed

    except Exception as e:
        logger.error(f"❌ 运行基准测试时出现异常: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Exception: {str(e)}", task_id, False, False



if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python benchmark.py <目录路径> [llm_model]")
        sys.exit(1)
    
    target_dir = sys.argv[1]
    llm_model = sys.argv[2] if len(sys.argv) > 2 else "default"
    run_benchmark(target_dir, llm_model)
