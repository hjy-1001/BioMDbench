import os
import shutil

base_path = "/home/jiyuan/Disk2/SPONGE_AGENT/benchmark"
l0_task1_pdb = os.path.join(base_path, "L0/task1/AF-P24941-F1-model_v6.pdb")
l2_task1_files = [os.path.join(base_path, "L2/task1/4b1y_D_ATP.mol2"), os.path.join(base_path, "L2/task1/4B1Y.pdb")]
l2_task2_pdb = os.path.join(base_path, "L2/task2/9GD6.pdb")
l2_task5_pdb = os.path.join(base_path, "L2/task5/1TUP.pdb")

def setup_task(level, task, input_files, prompt_content):
    dir_path = os.path.join(base_path, f"{level}/{task}")
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)
    
    # Clean directory (keep nothing but what we write)
    for f in os.listdir(dir_path):
        file_path = os.path.join(dir_path, f)
        if os.path.isfile(file_path):
            os.remove(file_path)
        elif os.path.isdir(file_path):
            shutil.rmtree(file_path)
        
    # Copy input files
    for f in input_files:
        shutil.copy(f, dir_path)
        
    # Write prompts.py
    with open(os.path.join(dir_path, "prompts.py"), "w", encoding='utf-8') as f:
        f.write('\n')
        f.write(f'agent_prompt= "{prompt_content}"\n')
        f.write('judge_prompt=f"""以上内容是由一个分子动力学模拟智能体生成的任务报告，其收到的任务指令是{agent_prompt} \\\n')
        f.write('    是请你以专业的分子动力学模拟专家的角度，对任务报告进行评估。评估指标包括：任务的解决是否科学、任务过程是否报错、答案能否自圆其说。最终输出以如下json格式返回，其中文件格式不要做任何修改：\n')
        f.write('        {{\n')
        f.write('            "success": "True or False",\n')
        f.write('            "generated_files": "[list of files]"\n')
        f.write('        }}\n')
        f.write('        """\n')

# L3 Tasks
setup_task("L3", "task1", l2_task1_files, "对上传的蛋白质-配体复合物文件进行溶剂环境下的全流程模拟。建模参数如下：最小化步数：50000步，预平衡步数：50000步，生产模拟步数：50000步。模拟完成后进行氢键分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L3", "task2", [l2_task2_pdb], "对上传的含有非标准残基的蛋白质文件进行溶剂环境下的基础分子动力学模拟。建模参数如下：最小化步数：50000步，预平衡步数：50000步，生产模拟步数：50000步。无须进行分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L3", "task3", [l0_task1_pdb], "对上传的蛋白质文件进行膜环境下的模拟及相互作用分析。建模参数如下：最小化步数：50000步，预平衡步数：50000步，生产模拟步数：50000步。模拟完成后进行相互作用分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L3", "task4", [l0_task1_pdb], "对上传的蛋白质文件进行溶剂环境下的自适应迭代模拟，使用自定义集合变量(Custom CV)。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L3", "task5", l2_task1_files, "对上传的小分子文件进行膜环境下的渗透性模拟，仅进行最小化。建模参数如下：最小化步数：50000步。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")

# L4 Tasks
setup_task("L4", "task1", [l2_task2_pdb], "对上传的含有非标准残基的蛋白质文件进行膜环境下的复合物模拟。建模参数如下：最小化步数：50000步，预平衡步数：50000步，生产模拟步数：50000步。模拟完成后进行RMSD分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L4", "task2", l2_task1_files, "对上传的蛋白质-配体复合物文件进行膜环境下的相互作用分析。建模参数如下：最小化步数：50000步，预平衡步数：50000步，生产模拟步数：50000步。模拟完成后进行相互作用分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L4", "task3", l2_task1_files, "对上传的蛋白质-配体复合物文件进行溶剂环境下的药物筛选增强采样流程（迭代模拟），使用自定义集合变量(Custom CV)。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L4", "task4", [l2_task2_pdb], "对上传的含有非标准残基的蛋白质文件进行溶剂环境下的迭代优化模拟。模拟完成后进行RMSD分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")

# L5 Tasks
setup_task("L5", "task1", [l2_task2_pdb], "对上传的含有非标准残基的蛋白质文件进行复杂膜环境下的迭代模拟。模拟完成后进行相互作用分析。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L5", "task2", l2_task1_files, "对上传的蛋白质-配体复合物文件进行膜环境下的通道传输机制分析（迭代模拟），使用自定义集合变量(Custom CV)。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L5", "task3", [l2_task2_pdb], "对上传的含有非标准残基的蛋白质文件进行膜环境下的变构路径探索（迭代模拟），使用自定义集合变量(Custom CV)。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")

# L6 Tasks
setup_task("L6", "task1", [l0_task1_pdb], "对上传的蛋白质文件进行QM/MM酶催化反应模拟。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L6", "task2", [l0_task1_pdb], "对上传的蛋白质文件进行细胞器级全原子模拟。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")
setup_task("L6", "task3", [l0_task1_pdb], "对上传的蛋白质文件进行多尺度（粗粒化到全原子）转换流程模拟。最终输出以json格式返回返回：[执行概要]：任务过程中的使用的方法，调用的工具及目的，产出的结果\\n[关键文件路径]：本次任务中产生的重要文件的路径")

print("All tasks initialized successfully.")
