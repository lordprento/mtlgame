#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "OSMStreetNetworkActor.generated.h"

/**
 * Holds the imported OSM highway network as a collection of USplineComponent paths.
 * Spawned by Scripts/ImportMontrealOSM.py (class name AOSMStreetNetworkActor).
 */
UCLASS(Blueprintable)
class MTLGAME_API AOSMStreetNetworkActor : public AActor
{
	GENERATED_BODY()

public:
	AOSMStreetNetworkActor();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "OSM")
	TObjectPtr<USceneComponent> SceneRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "OSM")
	TArray<TObjectPtr<USplineComponent>> RoadSplines;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "OSM")
	TArray<float> RoadWidths;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "OSM")
	TArray<FString> HighwayTypes;

	/** Append a world-space polyline as a named spline. Width is stored in Unreal cm. */
	UFUNCTION(BlueprintCallable, Category = "OSM")
	USplineComponent* AddRoadSpline(const TArray<FVector>& Points, float Width, const FString& HighwayType, const FString& RoadName);
};
