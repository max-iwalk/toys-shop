# 玩具商城 - 1-6年级玩具展示页面

## 技术栈
| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Vue Router + Pinia |
| 后端 | Python Flask + flask-cors |
| 数据库 | SQLite3 |
| Excel解析 | openpyxl |

## 项目结构
```
toys_shop/
├── frontend/src/
│   ├── views/
│   │   ├── Home.vue           # 首页
│   │   ├── Detail.vue         # 详情页
│   │   ├── Admin.vue          # 管理后台 - 玩具列表
│   │   └── ToyForm.vue        # 管理后台 - 新增/编辑表单
│   ├── components/
│   │   ├── ToyCard.vue        # 玩具卡片
│   │   ├── SearchBar.vue      # 搜索栏
│   │   ├── FilterPanel.vue    # 筛选面板
│   │   ├── CartDrawer.vue     # 购物车抽屉
│   │   ├── GradeTabs.vue      # 年级标签
│   │   ├── AdminTable.vue     # 管理后台表格
│   │   └── ExcelImport.vue    # Excel上传弹窗组件
│   ├── stores/
│   │   └── cart.js            # Pinia 购物车状态
│   ├── router/index.js
│   ├── api/toy.js
│   ├── App.vue
│   └── main.js
├── backend/
│   ├── app.py                 # Flask 主入口
│   ├── init_db.py             # 数据库初始化 + 预置示例数据
│   ├── toys.db                # SQLite 数据库
│   └── requirements.txt       # flask, flask-cors, openpyxl
└── README.md
```

## 功能特性
1. 按年级分类展示（1-6年级）
2. 玩具详情页
3. 搜索功能
4. 筛选功能（类型/价格）
5. 购物车功能
6. 管理后台（增删改查）
7. Excel批量导入

## API 接口
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/toys` | 获取玩具列表 |
| GET | `/api/toys/<id>` | 获取玩具详情 |
| GET | `/api/categories` | 获取类型分类 |
| POST | `/api/toys` | 新增玩具 |
| PUT | `/api/toys/<id>` | 编辑玩具 |
| DELETE | `/api/toys/<id>` | 删除玩具 |
| POST | `/api/toys/import` | Excel批量导入 |
| GET | `/api/template/download` | 下载Excel模板 |

## Excel 模板格式
| 名称 | 年级 | 价格 | 类型 | 图片URL | 描述 |
|------|------|------|------|---------|------|
| 木质拼图 | 1 | 29.9 | 益智 | https://... | 适合1年级学生的拼图玩具 |

## 实施步骤
1. 搭建后端 - Flask项目
2. 数据库初始化 - 建表+预置示例数据
3. 实现全部API
4. 搭建前端 - Vue3+Vite
5. 首页+详情页
6. 搜索+筛选
7. 管理后台
8. Excel导入功能
