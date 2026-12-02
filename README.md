# HG5585F 电信版固件构建

基于 [wuziwei/ponwrt-ZN504-HG5585F](https://github.com/wuziwei/ponwrt-ZN504-HG5585F) 源码，用 GitHub Actions 构建**烽火 HG5585F 电信版**（`fiberhome_hg5585f-ct`，AN7581）固件。

## 特点

- **跟随上游最新代码**：每次构建都 `git clone --depth 1` 上游 `master` 的最新提交，不锁版本。上游更新后，点一次构建即可吃到新代码。不做任何源码镜像。
- **保留上游全部定制**：HG5585F 的 WED/NPU 双核快路径、MT7916 中断亲和、PON 驱动、网络调优、honk eBPF 环境、`files/` 下的脚本与分区数据，全部原样保留。
- **只叠加插件开关**：用 `plugins.config` 在构建时合并到上游配置之上，不改动源码本身。
- **只产出 HG5585F CT**：关掉上游默认开启的其他机型（ZN504、XG-040G 等），只编译电信版，省时间。

## 插件

| 类别 | 内容 |
|---|---|
| 代理 | **Honk**（eBPF 零拷贝透明代理，上游原生方案）。核心按需用 `honk-install` 在线安装，不占固件体积 |
| DDNS | `luci-app-ddns` + `ddns-scripts` + Cloudflare |
| KMS | `vlmcsd` + `luci-app-vlmcsd` |
| OpenList | `openlist` + `luci-app-openlist` |
| 未启用 | HomeProxy / sing-box（按要求关闭） |

说明：`luci-proto-ipv6` / `luci-proto-ppp` 等协议包保持上游默认，未额外改动。

## 文件

- `.github/workflows/build.yml` — 主工作流
- `plugins.config` — 插件 overlay（构建时合并到上游配置末尾，覆盖上游默认值）
- `diy-part1.sh` — 运行上游 `scripts/customize.sh`，保留额外包与 PON 补丁
- `diy-part2.sh` — 合并配置、补内核 BTF/ccache 开关、`make defconfig` 并打印校验

## 如何构建

在 Actions 页面点 **Run workflow**（`workflow_dispatch`）即可。构建完成后：

- 固件上传到本次 Run 的 Artifacts（`HG5585F-CT-firmware`）
- 同时发布到本仓库 Releases，tag 形如 `2026.12.02-1630`

不需要手动改任何配置；要调整插件，改 `plugins.config` 后提交即可。

## 刷机

用配套工具 `xg-040g-md-auto-flash-uboot` 的「烽火 HG5585F 电信版」tab：

1. `① 开启 Telnet`
2. `② 备份并刷 U-Boot (stock2ubi)` → 浏览器打开 `http://192.168.1.1:3333/`
3. 网页里 6 步：刷 BL2 → 重建 UBI → 板级数据(`factory-1m.bin`) → 刷 U-Boot → 刷系统(本仓库的 sysupgrade.itb) → 启动系统
4. 首次进系统后按上游说明用 `honk-install` 安装 Honk 核心

⚠️ 华邦 Winbond `W29N02KVSIAF` 颗粒的批次要按工具的「修改版 → 官方版」两遍刷 U-Boot 流程；普通颗粒刷一次官方版即可。刷机过程严禁断电。
