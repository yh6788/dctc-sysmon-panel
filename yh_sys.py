#这里面放的都是sys相关信息，import的也都是最常用的库，不用特意安装的
#by yh6788,this file name is yh_sys.py
# 【平台兼容】✅ 跨平台；索引见 yh_modules_platform_index.md

import sys,time,os
import base64
import random # 引入random模块，用于随机选择填充字符

import socket
import platform


system = platform.system()
# ==================== 配置区 ====================
# print(f'system is {system}')

def port_open(host, port, timeout=0.3):
    """
    跨平台快速检测端口是否开放（Windows / Linux / macOS）
    
    Args:
        host (str): 主机地址，如 '127.0.0.1'
        port (int): 端口号，如 9527
        timeout (float): 连接超时时间（秒），默认 0.3
    
    Returns:
        bool: True 表示端口开放，False 表示关闭或超时
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        result = sock.connect_ex((host, port))
        return result == 0
    finally:
        sock.close()


def tiaojian(j1,j1s=''):
# def tiaojian_5(j1, j1s=''):
    if not isinstance(j1s, (list, tuple)):
        if isinstance(j1s, str) and j1s:
            j1s = [j1s]
        else:
            j1s = []
    j1s = [keyword for keyword in j1s if keyword]
    j1_lower = str(j1).lower()
    for keyword in j1s:
        keyword_lower = keyword.lower()
        if keyword_lower in j1_lower:
            # 找到 j1 中与 keyword 匹配的子字符串（保留大小写）
            start_idx = j1_lower.find(keyword_lower)
            matched_substring = str(j1)[start_idx:start_idx + len(keyword)]
            return matched_substring
    return False


# 与 yh_os.tiaojian_3 相同：在长字符串 j1 中匹配关键词列表 j1s 任一项，返回原文中匹配的子串，否则 False
tiaojian_3 = tiaojian


def jiami(operation: str, input_str: str) -> str:
    # ==============================================================================
    # 配置部分
    # ==============================================================================

    # 1. 替换映射表
    # 这是一个用于混淆Base64输出的替换表。
    # 目标是：输入Base64的字符，输出映射表中的字符。
    SUBSTITUTION_MAP = {
        'A': 'K', 'B': 'E', 'C': 'Z', 'D': 'Q', 'E': 'M', 'F': 'V', 'G': 'U',
        'H': 'P', 'I': 'S', 'J': 'H', 'K': 'T', 'L': 'J', 'M': 'F', 'N': 'L',
        'O': 'G', 'P': 'R', 'Q': 'D', 'R': 'W', 'S': 'X', 'T': 'Y', 'U': 'C',
        'V': 'B', 'W': 'I', 'X': 'O', 'Y': 'N', 'Z': 'A', 'a': '9', 'b': '8',
        'c': '7', 'd': '6', 'e': '5', 'f': '4', 'g': '3', 'h': '2', 'i': '1',
        'j': '0', 'k': 'y', 'l': 'x', 'm': 'w', 'n': 'v', 'o': 'u', 'p': 't',
        'q': 's', 'r': 'r', 's': 'q', 't': 'p', 'u': 'o', 'v': 'n', 'w': 'm',
        'x': 'l', 'y': 'k', 'z': 'j', '0': 'h', '1': 'g', '2': 'f', '3': 'e',
        '4': 'd', '5': 'c', '6': 'b', '7': 'a', '8': '!', '9': '@', '+': '#',
        '/': '$', '=': '%'
    }

    # 2. 反向替换映射表（解密用）
    REVERSE_SUBSTITUTION_MAP = {v: k for k, v in SUBSTITUTION_MAP.items()}

    # 3. 用于打破密文规律的【三个】固定随机填充字符
    # 注意：由于 SUBSTITUTION_MAP 的值中已经包含了所有的数字 0-9，我们使用 ^ 符号作为数字类型的代表。
    PADDING_CHAR_LETTER = 'z'  # 字母 (z 不在 SUBSTITUTION_MAP 的值中)
    PADDING_CHAR_SYMBOL = '~'  # 符号 (~ 不在 SUBSTITUTION_MAP 的值中)
    PADDING_CHAR_DIGIT_SUBSTITUTE = '^' # 代替数字 (^ 不在 SUBSTITUTION_MAP 的值中)

    # 所有可选填充字符池 (用于加密时随机选择，解密时清理)
    ALL_PADDING_CHARS = PADDING_CHAR_LETTER + PADDING_CHAR_SYMBOL + PADDING_CHAR_DIGIT_SUBSTITUTE

    # 4. 填充块大小
    MIN_PADDING_BLOCK = 1
    MAX_PADDING_BLOCK = 2
    # ====================================================
    # 【系统核心函数】
    # ====================================================
    """
    核心加解密/混淆函数，使用非标准的三步混淆法 (自定义替换、反转、填充)。
    
    参数:
    operation (str): 'encrypt' (加密/混淆) 或 'decrypt' (解密/解混淆)。
    input_str (str): 待处理的字符串。
    
    返回:
    str: 加密或解密后的结果字符串。
    """
    
    if 'jia' in operation.lower():
        """
        对输入的文本进行多层混淆加密处理。
        处理步骤：Base64编码 (支持中文) -> 替换 -> 反转 -> 随机填充。
        """
        try:
            # 1. Base64 编码 (处理中文)
            encoded_bytes = base64.b64encode(input_str.encode('utf-8'))
            b64_text = encoded_bytes.decode('utf-8')

            # 2. 替换混淆
            substituted_text = ''.join(SUBSTITUTION_MAP.get(char, char) for char in b64_text)

            # 3. 字符反转
            reversed_text = substituted_text[::-1]

            # 4. 随机填充 (使用三个固定字符进行随机插入)
            final_ciphertext = list(reversed_text)
            
            # 确定要添加的填充块数量（约为密文长度的 10%-20%）
            num_blocks = random.randint(len(final_ciphertext) // 10, len(final_ciphertext) // 5 + 1) 

            for _ in range(num_blocks):
                # 从三个固定字符中随机选择一个作为填充
                padding_char = random.choice(ALL_PADDING_CHARS)
                
                # 随机确定填充的长度
                padding_len = random.randint(MIN_PADDING_BLOCK, MAX_PADDING_BLOCK)
                
                # 创建填充块
                padding_block = padding_char * padding_len
                
                # 随机选择插入位置
                insert_index = random.randint(0, len(final_ciphertext))
                
                # 插入填充块
                final_ciphertext.insert(insert_index, padding_block)

            return "".join(final_ciphertext)

        except Exception as e:
            sys.stderr.write(f"加密失败: {e}\n")
            return ""

    elif 'jie' in operation.lower():
        """
        对输入的密文进行解密。
        处理步骤：清除填充 -> 反转 -> 反向替换 -> Base64解码。
        """
        try:
            # 1. 清除填充 
            # 移除所有属于 ALL_PADDING_CHARS 中的字符。
            cleaned_text = ""
            # 仅清除 ALL_PADDING_CHARS 中的三个字符，提高效率
            for char in input_str:
                if char not in ALL_PADDING_CHARS:
                    cleaned_text += char
            
            # 2. 字符反转
            reversed_text = cleaned_text[::-1]

            # 3. 反向替换
            desubstituted_text = ''.join(REVERSE_SUBSTITUTION_MAP.get(char, char) for char in reversed_text)
            
            # 4. Base64 解码
            decoded_bytes = base64.b64decode(desubstituted_text.encode('utf-8'))
            return decoded_bytes.decode('utf-8')

        except Exception as e:
            sys.stderr.write(f"解密失败，密文可能无效: {e}\n")
            return ""


def try_single_instance(proc_name=None, verbose=True):
    """
    进程名互斥锁：确保以 proc_name 标识的进程只运行一个实例。
    proc_name: 进程标识（用于 pgrep -f 匹配），默认使用当前脚本文件名。
    若检测到同名进程：等待 60 秒后再次检测，连续 3 次都检测到才 sys.exit(1)。
    依赖 pgrep（Linux 常用）；无 pgrep 时跳过互斥并给出说明。

    verbose: True 时在「检查通过」时输出一行状态；False 则仅在有冲突等待/最终退出时输出。

    注意：cron 常用「bash -c 'python3 /path/script.py'」启动，父进程 bash 的命令行里也含
    script 名，pgrep -f 会误匹配到父 shell。此处排除父进程 PID，避免把启动器当成第二实例。
    """
    import subprocess
    if proc_name is None:
        proc_name = os.path.basename(sys.argv[0]) if sys.argv else "python"
    current_pid = os.getpid()
    parent_pid = os.getppid()

    # 无 pgrep 则无法互斥，避免静默失效
    try:
        subprocess.run(
            ["pgrep", "-f", "__yh_sys_pgrep_probe__"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except FileNotFoundError:
        msg = (
            "[互斥锁] 未找到 pgrep 命令，互斥检查已跳过（可能多实例同时运行）。\n"
        )
        sys.stderr.write(msg)
        sys.stderr.flush()
        return
    except subprocess.TimeoutExpired:
        sys.stderr.write("[互斥锁] 警告：pgrep 探测超时，仍尝试互斥检测。\n")
        sys.stderr.flush()
    except Exception as e:
        sys.stderr.write("[互斥锁] 警告：pgrep 探测异常（%s），仍尝试互斥检测。\n" % e)
        sys.stderr.flush()

    def _has_other():
        try:
            result = subprocess.run(
                ['pgrep', '-f', proc_name],
                capture_output=True,
                text=True,
                timeout=5
            )
            pids = []
            if result.returncode == 0 and result.stdout.strip():
                pids = [int(p.strip()) for p in result.stdout.strip().split('\n') if p.strip()]
            # 排除自身与父进程（见 docstring：避免 bash -c 被误判）
            other = [p for p in pids if p != current_pid and p != parent_pid]
            return bool(other)
        except subprocess.TimeoutExpired:
            sys.stderr.write("[互斥锁] 警告：pgrep 超时，本次视为无其它实例。\n")
            sys.stderr.flush()
            return False
        except Exception as e:
            sys.stderr.write("[互斥锁] 警告：pgrep 失败（%s），本次视为无其它实例。\n" % e)
            sys.stderr.flush()
            return False

    for attempt in range(3):
        if not _has_other():
            if verbose:
                sys.stderr.write(
                    "[互斥锁] 通过：未发现其它「%s」实例，继续执行（本进程 PID=%s）。\n"
                    % (proc_name, current_pid)
                )
                sys.stderr.flush()
            return  # 无其他实例，继续执行
        if attempt < 2:
            sys.stderr.write(
                "[互斥锁] 冲突：检测到其它「%s」相关进程，60 秒后重试 (%s/2)…\n"
                % (proc_name, attempt + 1)
            )
            sys.stderr.flush()
            time.sleep(60)  # 等待 60 秒后再次检测
    sys.stderr.write(
        "[互斥锁] 失败：连续 3 次仍存在其它实例，本次退出（标识「%s」）。\n" % proc_name
    )
    sys.stderr.flush()
    sys.exit(1)  # 连续 3 次都有同名进程，退出


def headers(to='bot'):
    to=to.lower()
    bot_user_agent={
    "User-Agent":"Mozilla/5.0 (compatible; dctcbot/0.1; +https://www.mkcmd.com)",
    }
    # headers={}
    if 'bot' in to:

        headers ={
        # "Referer":'www.hqbsh.com',
        "Referer":'www.google.com',
        "Accept-Encoding":"gzip, deflate",
        "Accept-Language":"zh-CN,zh;q=0.8",
        "Connection":"keep-alive"
        }
        headers.update(bot_user_agent)
    elif 'agent' in to:
        # headers.update(bot_user_agent)
        headers = bot_user_agent.copy() 
    elif 'baidu' in to:
        headers ={
        "Referer":'https://www.baidu.com',
        "User-Agent":"Mozilla/5.0 (compatible; Baiduspider-render/2.01; +http://www.baidu.com/search/spider.html)",
        "Accept-Encoding":"",
        "Accept-Language":"zh-CN,zh;q=0.8",
        "Connection":"keep-alive"
        }
    else:
        headers={
        # "User-Agent":"Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/44.0.2403.157 Safari/537.36",
        "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Apple dctcbot/537.36 (KHTML, like Gecko) Chrome/77.0.3835.0 Safari/537.36",
        }
    return headers

if __name__ == '__main__':
    txt='996.126.564abcdefg hello word,nice to \nsee you ，你好。'
    txt=input('请输入明文以加密：')
    a=jiami('jia',txt)
    print(a)
    b=jiami('jie',a)
    print(b)