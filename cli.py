"""命令行：传入两个 WAV 路径，输出重叠时间段表格。"""
import sys
from overlap import get_overlap_table


def main():
    if len(sys.argv) != 3:
        print("用法: python cli.py <wav1> <wav2>", file=sys.stderr)
        sys.exit(1)
    path1, path2 = sys.argv[1], sys.argv[2]
    try:
        _, table_text = get_overlap_table(path1, path2)
        print(table_text)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
