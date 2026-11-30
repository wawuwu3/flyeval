<?php
	require_once "mysql.class.php";
  //header('Content-Type: text/html; charset=UTF-8');  
	//引入发送邮件类
	require("smtp.php"); 
	//使用163邮箱服务器
	$smtpserver = getenv('RFLYSIM_SMTP_HOST');
	//163邮箱服务器端口 
	$smtpserverport = (int) (getenv('RFLYSIM_SMTP_PORT') ?: 465);
	//你的163服务器邮箱账号
	$smtpusermail = getenv('RFLYSIM_SMTP_FROM');
	//收件人邮箱
	$smtpemailto = $_POST['email'];
	//你的邮箱账号(去掉@163.com)
	$smtpuser = getenv('RFLYSIM_SMTP_USER');//SMTP服务器的用户帐号 
	//你的邮箱密码
	$smtppass = getenv('RFLYSIM_SMTP_PASSWORD'); //SMTP服务器的用户密码 
	//邮件主题 
	$mailsubject = "[RflySim] Download links of installation iso from rflysim.com";
	//邮件内容 
	//echo $_POST['name'];
		
	//$mailbody = $_POST['msg'];
	//$mailbody = "Hello ".$_POST['name'].",\n   Here is the latest download links:\n   https:*********.com.\nSincerely,\n\nBUAA RFLY: Beihang Reliable Flight Control Group.";
	
	$haystack = $_POST['name'];
	$needles = ["TestUser", "Hello","John","Alice","MyName"];
	 
	foreach ($needles as $needle) {
		if (strpos(strtolower($haystack), strtolower($needle)) !== false) {
			echo 0;
			exit;
		}
	}

	// $haystack = $_POST['email'];
	// $needles = ["jwkernsinc@jwkernsinc.com", "beka.ansley@gmail.com","STACEY@PXGDEVELOPMENT.COM","doubleaautobody@frontier.com","DAVID.S@LIFECOATINGS.COM","doug.kaplan@meridianbioscience.com","doubleaautobody@frontier.com","abdulmalekinhari912@gmail.com","Randolph_ty@icloud.com","abdulmalekanahari@gmail.com","meridian_bioscience@vmox.com","dgordon@agvance.net","JOHN.LAKE@SARASOTAFL.GOV","meridian_bioscience@vmox.com","JOHN.LAKE@SARASOTAFL.GOV","AP@KINGGREEN.COM","ADINEEN@THECLUBSSI.COM","DALIUS993@GMAIL.COM","SINCERELYSHARI@GMAIL.COM","PGWYNN@BALTJC.ORG","jmarquez@cityofgolden.net","Farrellkessler@gmail.com","JOHN@AVANTADJUSTING.COM","ronniehunt61@gmail.com","LOVEBUGJH@YAHOO.COM","KIM@GOULDCONSTRUCTION.COM","tnvgnxvg@testform.xyz"];
	 
	// foreach ($needles as $needle) {
	// 	if (strpos(strtolower($haystack), strtolower($needle)) !== false) {
	// 		echo 0;
	// 		exit;
	// 	}
	// }

	if (strlen($_POST['name']) == 10) {
		// $haystack = $_POST['email'];
		// $needles = ["jwkernsinc", "gmail","PXGDEVELOPMENT","frontier","LIFECOATINGS","meridianbioscience","icloud","vmox","agvance","SARASOTAFL","KINGGREEN","THECLUBSSI","BALTJC","cityofgolden","AVANTADJUSTING","YAHOO","GOULDCONSTRUCTION","testform"];
		
		// foreach ($needles as $needle) {
		// 	if (strpos(strtolower($haystack), strtolower($needle)) !== false) {
		// 		echo 0;
		// 		exit;
		// 	}
		// }

		if (preg_match('/^[a-z]{10}$/', $_POST['name'])) {
			echo 0;
			exit;
		}

	}

	if($_POST['lang']=='en'){
		$mailtype = "HTML";
		$mailbody = "<b>Dear ".$_POST['name']."</b>,<br><br>   Thank you for your attention. The download link for RflySimToolchain v4.12-20260326 (cover all functions of RflySimBasic version) with many advanced functions has also released for free. You can download the Toolchain via Onedrive  https://1drv.ms/f/s!AumI9wM9CHrXou02EWLuwKozkM-I-w , and visit https://rflysim.com/doc/en to download PPTs. <br><br>Best,<br><br>Rflysim Maintenance Group";
	}else{
		$mailtype = "HTML";
		$mailsubject = "【RflySim工具链】安装包下载链接";
		//$name1 = iconv("UTF-8","GB2312",$_POST['name']);
		$name1=$_POST['name'];
		$mailbody = "<b>您好 ".$name1."</b>，<br><br>
        感谢您对RflySim智能无人集群系统开发工具链的关注<br> 
        1） 我们的最新版RflySim工具链v5.00版本已经正式发布，新版本覆盖旧版的所有功能，更加完整的例程框架，更加强大的视觉、集群仿真功能，更加逼真的三维引擎场景开发功能。更多功能详细介绍请见：<a target='_blank' href='http://rflysim.com'>http://rflysim.com</a> <br>
        2）【RflySimToolchain v5.00-20260728下载地址】：<a target='_blank' href='https://pan.baidu.com/s/1sLqFWw1L4GFJH7daGAtN5w?pwd=b122'>https://pan.baidu.com/s/1sLqFWw1L4GFJH7daGAtN5w?pwd=b122</a> （安装方法见：云盘中的readme.txt或安装包内的HowToInstall.pdf，使用方法见：安装目录\HowToUse.pdf）。 <br>
		3）RflySim工具链的安装直接运行OnekeyScript.exe即可，满足视觉/集群/三维场景等开发需求。若电脑上安装有MATLAB会自动识别并安装对应的Simulink建模库和自动代码生成支持包。<br>   
		<br>
		RflySim v5.00-20260728版更新日志： <br>
		注意1：4.12版本开始RflySim工具链已经完全脱离MATLAB依赖，直接运行OnekeyScript.exe即可安装。<br>  
		注意2：5.00版本开始，RflySim工具链已经开始启用入口UI，请点击桌面RflySim快捷方式来访问。<br> 
		<br>
		2026年07月28日 v5.00<br>
		1. 提升RflySim3D/RflySimUE5在高分辨率屏幕下的显示清晰度<br>
		2. 修复RflySim Skills无法生效的问题，详见1.RflySimIntro/2.AdvExps/e15.RflySim_Skills<br>
		3. RflySimUE5的版本更新到UE 5.8，更好地兼容AI等开发。<br>
		4. CopterSim的执行器通道限制，从8个放开到10个，支持三旋翼/四旋翼垂起仿真，见：4.RflySimModel/2.AdvExps/e4_VTOLModelCtrl<br>
		5. RflySim统一UI完成智能AI助手的开发，以集成平台。<br>
		6. 修复部分beta版存在的bug<br>
		7. RflySim统一UI增加论文科研栏目<br>
		<br>
		2026年07月02日 v5.00Beta<br>
		1. 新增RflySim统一UI入口，见桌面RflySim快捷方式，提升平台易用性与AI辅助开发能力。<br>
		2. RflySim3D/RflySimUE5新增导入FBX等常见三维格式的功能，无需经过UE渲染即可快速导入模型。<br>
		3. 升级CopterSim的Qt版本，提升界面美观性和高分辨率屏幕下的显示效果。<br>
		4. 优化SimCreate软件，提升显示效果和修复功能。<br>
		5. 完成PX4 1.15-1.17所有版本固件的支持与测试（QGC已升级更新，支持上述版本）<br>
		6. 推出RosTrans工具，可以快速创建ROS开发环境，专注ROS内算法开发。<br>
		7. 推出RflySim地面站，支持飞思全系标品的初始化配置、批量部署、一键飞行等功能。<br>
		8. 推出虚拟实验室（RflySimUE5内置），支持无人机/机器人的组装、调试、飞行训练以及设计等。<br>
		9. 全面启用智能综合简化模型（DLL模型+MAVLink）来替代部分视觉和集群实验，降低PX4_SITL波动导致的飞行不稳定问题，提升仿真成功率。<br>
		10. 新增大量例程（例如，三维特效、仿真吊舱、AI Skills等），详见统一UI的例程更新视图。<br>
		11. 修复PX4Official和QGC刷入固件后SIH无法启用的问题<br>
		12. 新增GCS-Lite地面站，作为飞思所有硬件配置的统一入口<br>
		13. 更新相关论文资源文件夹，提供源码和论文原文，详见RflySimAPIs/PaperRes<br>
		14. 更新RflySimSDK的API网页系统<br>
		15. 新增无人机YOLO跟随实验，见8.RflySimVision/2.AdvExps/e17_YoloDroneFollow<br>
		16. 修复视觉比赛例程在最新CPU系统中飞行不稳定的问题，详见8.RflySimVision/1.BasicExps/4_CompSlamNav等<br>
		<br>
		2026年03月26日 v4.12<br>
		1. 更新机器人大赛的例程bug<br>
		2. 更新例程文档。<br>
		<br>
		2026年03月19日 v4.12<br>
		1. 批量更新bat，在RflySim3D启动脚本后面，增加预切换地图指令，提升场景加载时间。可参考：RflySimAPIs/SITLRunFw.bat<br>
		2. CopterSim更新，限制广播通信，解决局域网干扰问题。<br>
		3. 修复部分大模型控制例程bug<br>
		4. 新增基于规则策略的3v3无人机区域防守系统实验，见2.AdvExps/e7.AISwarmCtrlExp/1.MultiUAVGameSimple<br>
		5. 新增开放鱼眼和光流传感器，详见8.RflySimVision/VisionSensorAPI.pdf<br>
		6. 修复机器人比赛例程的bug<br>
		<br>
		2026年03月11日 v4.12<br>
		1. DLL和exe生成脚本支持同时生成Windows和Linux版本。<br>
		2. 解决CopterSim的CSV日志时间戳问题的bug<br>
		3. 发布机器人比赛的新例程，见8.RflySimVision/1.BasicExps/7.RobotCom26Basic<br>
		4.新增打击爆炸的特效demo，见3.RflySim3DUE/0.ApiExps/e8_RflySim3DEffect<br>
		<br>
		2026年03月04日 v4.12<br>
		1. 紧急修复自动代码生成控制器，因px4io问题导致CPU占用过高的bug<br>
		2. 修复桌面RflyTools中没有WinWSL快捷方式的bug<br>
		3. 更新部分章节的Readme实验文档。<br>
		<br>
		2026年02月06日 v4.12<br>
		1. 大幅提升视觉传感器的效率，提升频率和最大数量<br>
		2. 激光点云协议统一和修改，SendProtocol[7]位控制是否发送分割信息，默认不发送节省带宽。<br>
		3. SendProtocol[7]为1时，发送分割图以RGB555方式编码，粒度更细致。例程搜索segment相关。<br>
		4. 深度转点云传感器优化，增加分割信息发送<br>
		5. RflySim3D的其他UI优化与bug修复。<br>
		6. 修复exe安装脚本因文件占用删除失败而卡住的bug<br>
		7. 解决Simulink logger日志模块，中文路径生成代码报错的bug。<br>
		8. 新增展厅场景ExhibitionHall.zip<br>
		9. 更新自动代码生成的日志记录功能，增加高效日志记录模块。详见：5.RflySimFlyCtrl/0.ApiExps/5.Log-Write-Read<br>
		<br>
		2026年01月31日 v4.12<br>
		1. 更新一键安装脚本OnekeyScript的界面，支持鼠标点击配置选项，支持进阶配置，更易用清晰。<br>
		2. OnekeyScript.exe和uninstall.exe重构完成，可双击直接运行，RflySim工具链已支持完全脱离MATLAB独立安装与运行。<br>
		3. 增加MATLAB自动识别与注册机制，电脑上所有MATLAB可以自动发现RflySim并进行注册与更新（可以先exe按照平台，后续根据需求安装MATLAB）。<br>
		4. 部分文档和例程的升级，解决部分Simulink例程的MATLAB版本过高无法打开的问题。<br>
		5. 解决视觉IMU传感器的加速度接口轴向问题<br>
		6. 优化MATLAB自动识别注册机制的异常处理，增加充足的修复提示。<br>
		7. 优化深度转点云的传输协议以及点云坐标系，详见8.RflySimVision/0.ApiExps/1-UsageAPI/3.PointCloudAPI/4.DepthPointCloudDemo<br>
		8. 大幅提升RflySim3D传感器取图与传输效率，延迟更低帧率更稳定<br>
		<br>
		2026年01月10日 v4.11<br>
		1. 更新修复RflySimAPIs例程和Readme文档。<br>
		2. 更新RflySimUE5修复部分bug。<br>
		3. 新增视觉8.RflySimVision例程2.AdvExps：e14_odomLiDAR3DPc/e15_TFTreeConstruction/e16_ESDFPathPlan<br>
		<br>
		2025年12月30日 v4.11<br>
		1. 更新RflySimAPIs下的例程Readme的pdf到最新版格式，修复链接引用问题。<br>
		2. 对RflySim3D进行Bug修复。<br>
		3. 修复自动代码生成SITL控制器控制不响应的bug。<br>
		<br>
		2025年12月18日 v4.11<br>
		1. 新增机器狗的蓝图控制模型与接口<br>
		2. 新增三旋翼垂起模型和控制接口<br>
		3. 新增灯光秀控制理解和接口。<br>
		4. 新增管道特效编辑端口<br>
		5. 优化更新各种例程<br>
		6. CopterSim新增更全面的日志记录功能<br>
		<br>
		2025年12月09日 v4.11<br>
		1. 更新CopterSim支持转发自定义MAVLINK消息<br>
		2. 更新RflySim3D修复地形高度匹配接口/激光点云里程计数据/云台吊舱控制万向锁等问题<br>
		3. 更新Readme.pdf修复链接无法跳转的bug<br>
		4. 新增部分集群例程<br>
		<br>
		2025年12月03日 v4.11<br>
		1. 修复CopterSimNoUI不响应三维ID修改的bug<br>
		2. CopterSim传感器发送模式改成保频率<br>
		3. RflySim3D更新，bug修复<br>
		4. 例程库更新，各种bug修复<br>
		5. VisCreate更新，bug修复<br>
		6. 更新ExpsMap.html，解决部分链接失效问题。<br>
		<br>
		2025年11月24日 v4.10<br>
		1. 完善大模型控制例程<br>
		2. 更新RflySimUE5三维导入接口<br>
		3. 优化WSL的备份速度<br>
		4. 更新Python环境支持强化学习训练genesis-world<br>
		5. 解决CopterSim组播失败的问题。<br>
		6. 增加WSL下PX4+Gazebo仿真例程，见2.RflySimUsage/0.ApiExps/e14_GazeboSim<br>
		7. 提升穿框穿环例程成功率（改善框识别算法），见8.RflySimVision/1.BasicExps/1-VisionCtrlDemos/e4_CrossRing<br>
		8. 改善PX4ROS2直连例程的成功率（优化WSL2的通信模式选择），见6.RflySimExtCtrl/0.ApiExps/e19_uXRCE-DDS_ROS2CtrlExps<br>
		9. 优化Simulink建模库中的加速度等传感器模型，解决高机动性时发散的bug。<br>
		<br>
		2025年11月14日 v4.10<br>
		1. CopterSim增加以Json格式指定通信的Ip地址，满足docker等环境支持。<br>
		2. 更新API文档，同步最新接口。<br>
		3.优化WinWSL环境/WinWSL2-GPU外挂环境/Python环境，兼容性更强。<br>
		4. 优化固定翼书稿例程，修复视觉控制例程的一些bug。<br>
		5. 更新CopterSim的发送机制，大幅提升WSL2环境下的稳定性。<br>
		6. 优化bat脚本请求管理员权限机制，取消授权不会报错。<br>
		7. 修复视觉大模型比赛例程bug。<br>
		8. 修复健康管理例程在新WinWSL的运行错误问题。<br>
		9. Rflysim3D日常更新维护。<br>
		10. 修复部分视觉ROS程序无法编译的bug。<br>
		<br>
		2025年11月07日 v4.10
		1. 增加DistSim分布式仿真（限完整版）和相关Python接口<br>
		2. 修复飞控自动代码生成，PX4和Simulink无法正常切换的bug<br>
		<br>
		2025年11月05日 v4.10
		1. 解决无人小车行驶异常问题，见：4.RflySimModel/1.BasicExps/e3_CarAckermanModeCtrl<br>
		2. 解决1.14和1.15固件连接QGC缓慢的问题。<br><br>
		3. 解决吊舱例程运行失败的问题8.RflySimVision/2.AdvExps/e1_CameraKeyDemoOnUbuntu
		4. 增加带GPU加速的WSL增量包，见https://pan.baidu.com/s/1-IdhF-GCVS9jPh4eOmas3w?pwd=suj6 <br>
		5. 修复PX4Official、PX4CMD等命令在WSL2模式下失效的bug<br>
		<br>
		2025年10月30日 v4.10<br>
		1. 进一步提升CopterSim的实时性<br>
		2. 新旧WSL编译器分为两个安装包发布<br>
		3. RflySim3D持续更新，提升用户体验<br>
		4. 例程更新，修复部分bug<br>
		5. 8.RflySimVision/1.BasicExps/5.LLMUavComp切换为GPS定位源，提升操控体验。<br>
		<br>
		2025年10月15日 v4.10<br>
		1. VcXsrv版本升级，提升显示效果<br>
		2. 修复Python环境serial模块报错，增加json5模块。<br>
		3. 修复NS-3编译问题。<br>
		<br>
		2025年9月29日 v4.10<br>
		1. 增加具身智能比赛（本地大模型）无人机控制例子。见8.RflySimVision/1.BasicExps/5.LLMUavComp<br>
		2. RflySim3D更新，进一步完善模型库和UI操作。<br>
		3. CopterSim更新，修复固定翼仿真失败的bug<br>
		4. VisCreate更新，新增ROS1/ROS2的Python/C++最小demo生成按钮。<br>
		5. 新增集群控制例子，见10.RflySimSwarm/0.ApiExps/e8.ROS2_Matlab（ROS控制）和e9.MultVehiclesStart（异构载具仿真）<br>
		6. 固定翼书稿例程进一步校验完善。<br>
		<br>
		2025年9月24日 v4.10<br>
		1. 增加一个反恐场景，名字为TerrorTest<br>
		2. 更新WSL预装库，优化视觉例程部署流程、编译速度和安装包大小。<br>
		3. 修复固定翼书稿例程，见5.RflySimFlyCtrl/1.BasicExps/e10-FixedWingCtrl<br>
		4. 下放完整的视觉SLAM比赛穿环、避障、跟踪小车和降落例程到免费版，见8.RflySimVision/1.BasicExps/4_CompSlamNav<br>
		<br>
		2025年7月20日 v4.00<br>
		1. 更新CopterSim修复SITL不稳定的bug，修复CopterSimNoUI显示bug，提升稳定性。<br>
		2. 更新CopterSim，完善SiH模式的支持，进一步提升大规模集群仿真时的稳定性。<br>
		3. 更新RflySim3D，增加UI界面，修复部分bug，增加日志记录与回放功能（测试中）<br>
		4. 第5章底层开发新增电机输出例程：5.RflySimFlyCtrl/0.ApiExps/20.FlyCtrlsSingalsTest，适配各种实飞场景。<br>
		5. 修复10.RflySimSwarm的Simulink集群控制库链接问题。<br>
		6. 故障注入例程新增故障注入RflySim3D提示并进一步完善，见7.RflySimPHM/1.BasicExps<br>
		7. 进一步完善大模型控制无人机例程。<br>
		8. 新增PC性能调优步骤HowToFix.pdf，进一步提升稳定性，解决飞行仿真抖动问题。<br>
		<br>
		2025年06月30日 v4.00beta<br>
		1. 新增SimCreate软件<br>
		2. RflySim3D升级4.00，新增UI操控界面和更方便的物体创建功能<br>
		3. 新增大模型无人机控制例程（暂限完整版）6.RflySimExtCtrl/3.CustExps/e1.LLM_CtrlUAVExps（大模型控制接口）<br>
		4. 优化无人车控制例程。4.RflySimModel/2.AdvExps/e6_CarR1DiffCtrl<br>
		5. 新增电池故障例程7.RflySimPHM/1.BasicExps/e8_BatteryFault<br>
		<br>
		4.0计划新增功能（持续更新中）：<br>
		1. DistSim分布式管理软件：支持单台电脑控制所有仿真计算机和机载计算机，完成复杂分布式仿真任务。<br>
		2. VisCreate视觉传感器配置与预览软件：以图形界面的方式创建视觉传感器并预览，保存为Config.json。<br>
		3. ROSTrans转发工具：支持mavros和视觉传感器使用C++程序转发到WSL空间，实现更方便的ROS无人机/机器人控制接口。<br>
		4. DistVisSwarm多机协同视觉开发套件：支持在Gazebo环境中开发多机视觉协同算法（单台电脑非实时），并迁移RflySim3D分布式仿真（多台电脑实时），再到多台真机实验解决方案。<br>
		5. 新增鱼眼相机、全景相机、四目鱼眼环视相机、毫米波雷达、声呐等多模态传感器。<br>
		6. RflySim3D支持机器人+机器狗的蓝图控制模型，以及完整的AI训练解决方案。支持英伟达Isaac Sim算法接入，构建全方位具身智能AI训练解决方案。<br>
		7. 基于Python DLL综合模型的强化学习、深度强化学习加速训练框架。<br>
		8. 全方位大模型控制功能接入。<br>
		9. 基于RflySimUE5的虚拟实验室：支持无人机的装调配虚拟实验，支持无人机组装与性能估算，导出三维模型+运动模型到RflySim，进行后续HITL仿真和真机实验。<br>
		10. PX4 1.16固件支持。<br>
		<br>

		祝好，<br><br>
		Rflysim维护小组, 咨询请发邮件service@rflysim.com <br> 
		或微信扫码关注<飞思实验室>官方公众号号，后加入微信或QQ群进行交流<br> 
		<img src='http://rflysim.com/images/Feisi.jpg' width='230px'> 
		";
		//<img src="http://rflysim.com/images/Feisi.jpg" width="230px">
		$mailbody =iconv("UTF-8","GB2312",$mailbody);
	}

	//$mailbody = "姓名：".$_POST['name']."\n邮箱：".$_POST['email']."\n公司：".$_POST['company']."\n主题：".$_POST['subject']."\n内容：".$_POST['message'];
	//邮件格式（HTML/TXT）,TXT为文本邮件 
	


	$email = $_POST['email'];
	
	//判断邮箱是否合法
	if (filter_var($email, FILTER_VALIDATE_EMAIL)) {

		//这里面的一个true是表示使用身份验证,否则不使用身份验证. 
		$smtp = new smtp($smtpserver,$smtpserverport,true,$smtpuser,$smtppass);
		//是否显示发送的调试信息 
		$smtp->debug = FALSE;

		$isSend = $smtpserver && $smtpuser && $smtppass && $smtpusermail && $smtpemailto && @$smtp->sendmail($smtpemailto, $smtpusermail, $mailsubject, $mailbody, $mailtype); 
		if($isSend){
			echo 1;
			$iTime=$_SERVER['REQUEST_TIME'];
			$iTime=date("Y-m-d H:i:s", $iTime); 
			$iIP=$_SERVER['REMOTE_ADDR'];
			$iBrwAgent=$_SERVER['HTTP_USER_AGENT'];
			if($iIP=="::1"){
				$iIP="117.136.38.136";
			}
			// $json=file_get_contents('http://free.ipwhois.io/json/'.$iIP);
			// $arr=json_decode($json);	
			// $iLocation=$arr->continent."-".$arr->country."-".$arr->country_code."-".$arr->region."-".$arr->city."-".$arr->isp."-Lat:".$arr->latitude."-Lon:".$arr->longitude;	
			$iLocation = "";
			$email = $_POST['email'];
			$name = $_POST['name'];
			$company=$_POST['company'];
			$subject = $_POST['subject'];
			$message=$_POST['msg'];
			$lang = $_POST['lang'];
			$country = "";
			$city = "";
			// $country = $arr->country;
			// $city = $arr->city;
			$sqltool=new sqltool();
			$sql="replace into UsrEmailList(email,name,company,subject,msg,Time,IP,Location,BrwAgent,Lang,country,city) values ('$email','$name','$company','$subject','$message','$iTime','$iIP','$iLocation','$iBrwAgent','$lang','$country','$city')";	
			$sqltool->execute_dql($sql);
		}else{
			echo 0;
			$iTime=$_SERVER['REQUEST_TIME'];
			$iTime=date("Y-m-d H:i:s", $iTime); 
			$iIP=$_SERVER['REMOTE_ADDR'];
			$iBrwAgent=$_SERVER['HTTP_USER_AGENT'];
			if($iIP=="::1"){
				$iIP="117.136.38.136";
			}
			// $json=file_get_contents('http://free.ipwhois.io/json/'.$iIP);
			// $arr=json_decode($json);	
			// $iLocation=$arr->continent."-".$arr->country."-".$arr->country_code."-".$arr->region."-".$arr->city."-".$arr->isp."-Lat:".$arr->latitude."-Lon:".$arr->longitude;	
			$iLocation = "";
			$email = $_POST['email'];
			$name = $_POST['name'];
			$company=$_POST['company'];
			$subject = $_POST['subject'];
			$message=$_POST['msg'];
			$lang = 'error';
			$country = "";
			$city = "";
			// $country = $arr->country;
			// $city = $arr->city;
			$sqltool=new sqltool();
			$sql="replace into UsrEmailList(email,name,company,subject,msg,Time,IP,Location,BrwAgent,Lang,country,city) values ('$email','$name','$company','$subject','$message','$iTime','$iIP','$iLocation','$iBrwAgent','$lang','$country','$city')";	
			$sqltool->execute_dql($sql);
		}


	} else {
		echo 0;
	}

?>
