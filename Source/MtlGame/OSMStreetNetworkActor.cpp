#include "OSMStreetNetworkActor.h"

AOSMStreetNetworkActor::AOSMStreetNetworkActor()
{
	PrimaryActorTick.bCanEverTick = false;
	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	SetRootComponent(SceneRoot);
}

USplineComponent* AOSMStreetNetworkActor::AddRoadSpline(
	const TArray<FVector>& Points,
	float Width,
	const FString& HighwayType,
	const FString& RoadName)
{
	if (Points.Num() < 2)
	{
		return nullptr;
	}

	const FName SplineName = RoadName.IsEmpty()
		? *FString::Printf(TEXT("RoadSpline_%d"), RoadSplines.Num())
		: FName(*RoadName);

	USplineComponent* Spline = NewObject<USplineComponent>(this, SplineName);
	if (!Spline)
	{
		return nullptr;
	}

	Spline->SetupAttachment(GetRootComponent());
	Spline->SetMobility(EComponentMobility::Static);
	Spline->CreationMethod = EComponentCreationMethod::Instance;
	AddInstanceComponent(Spline);
	Spline->RegisterComponent();
	Spline->ClearSplinePoints(false);
	for (int32 Index = 0; Index < Points.Num(); ++Index)
	{
		Spline->AddSplinePointAtIndex(Points[Index], Index, ESplineCoordinateSpace::World, false);
	}

	const FVector Scale(1.0f, FMath::Max(Width / 100.0f, 0.5f), 1.0f);
	for (int32 Index = 0; Index < Spline->GetNumberOfSplinePoints(); ++Index)
	{
		Spline->SetScaleAtSplinePoint(Index, Scale, false);
	}

	Spline->SetClosedLoop(false, false);
	Spline->UpdateSpline();
	Spline->ComponentTags.Add(FName(TEXT("OSM_Road")));
	if (!HighwayType.IsEmpty())
	{
		Spline->ComponentTags.Add(FName(*HighwayType));
	}

	RoadSplines.Add(Spline);
	RoadWidths.Add(Width);
	HighwayTypes.Add(HighwayType);
	return Spline;
}
