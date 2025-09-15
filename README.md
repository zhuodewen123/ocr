# 1.项目结构
## 1).env
环境配置文件 \n

## 2)requirements.txt
项目所需依赖 \n

## 3)python文件
main.py             # 主启动类(FastAPI) \n
interface.py        # 接口 \n
ocr.py              # 接口实现(业务) \n
logger_config.py    # 全局日志配置 \n



# 2.环境
## 1)安装python
### [1]更新系统包列表
sudo apt update
### [2]安装 Python 3.12
sudo apt install -y python3.12
### [3]验证安装
python --version

## 2)安装 pip
### [1]安装
sudo apt install -y python3-pip
### [2]验证安装
pip --version

## 3)venv虚拟环境
### [1]切换到root用户
sudo su root
### [2]安装虚拟环境
sudo apt update
### [3]根据python版本选择安装包(注意替换python3.12中的版本号)
sudo apt install python3.12-venv -y
### [4]创建虚拟环境目录
python3 -m venv ~/paddle_env
### [5]激活虚拟环境
source ~/paddle_env/bin/activate
### [6]验证激活 (命令提示符会显示环境名, 后续步骤均在虚拟环境中进行)
(paddle_env) root@HKB727:/home#



# 3.启动项目
## 1)安装所需依赖
python -m pip install -r requirements.txt

## 2)运行项目
python main.py