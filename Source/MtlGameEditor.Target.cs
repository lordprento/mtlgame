using UnrealBuildTool;
using System.Collections.Generic;

public class MtlGameEditorTarget : TargetRules
{
	public MtlGameEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("MtlGame");
	}
}
